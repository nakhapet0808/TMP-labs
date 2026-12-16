# Исходный код
Полный проект с исходными путями и тестами — в [project.zip](project.zip).

## sigscan/make_testdata.sh

```bash
#!/bin/sh
set -eu
python3 - "${1:-1}" <<'PY'
from pathlib import Path
import random,sys
v=int(sys.argv[1])
if not 1<=v<=8: raise SystemExit("Variant must be 1..8")
s=bytes.fromhex(["cafebabe0001","4d5a9000dec0de","1337c0de1337","baadf00d563152",
                 "0badc0ffee","feedface47525034","5589e5ebfe9090","abababac"][v-1])
r=random.Random(42)
data=r.randbytes(10000)
while s in data: data=r.randbytes(10000)
for name,body in {
    "testdata/clean.txt": b"Hello, world!\n", "testdata/random.bin":data,
    "testdata/empty.bin":b"", "testdata/partial.bin":s[:-1], "testdata/exact.bin":s,
    "testdata/infected.bin":bytes(5000)+s+bytes(100), "testdata/tricky.bin":b"xx"+s[:2]+s,
    "testdata/noaccess.bin":s, "testdata/sub/hidden.bin":s,
    "extra/edge.bin":bytes(65534)+s, "extra/large.bin":bytes(5*1024*1024)+s,
    "extra/multi.bin":s+bytes(65535-len(s))+s+s,
    "extra/prefix.bin":s[:1]+s, "extra/overlap.bin":s+s[2:] if v==3 else s+s,
}.items():
    path=Path(name)
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists(): path.chmod(0o644)
    path.write_bytes(body)
    if path.name=="noaccess.bin": path.chmod(0)
print("Variant",v,"signature",s.hex(" ").upper())
PY
```

## sigscan/src/main.c

```c
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

extern long find_sig(const uint8_t *, long, const uint8_t *, long);
extern long scan_file(const char *, const uint8_t *, long);
extern long count_sig(const char *, const uint8_t *, long);
extern long scan_dir(const char *, const uint8_t *, long);

static const uint8_t SIGNATURE[] = {
#if VARIANT == 1
    0xCA,0xFE,0xBA,0xBE,0x00,0x01
#elif VARIANT == 2
    0x4D,0x5A,0x90,0x00,0xDE,0xC0,0xDE
#elif VARIANT == 3
    0x13,0x37,0xC0,0xDE,0x13,0x37
#elif VARIANT == 4
    0xBA,0xAD,0xF0,0x0D,0x56,0x31,0x52
#elif VARIANT == 5
    0x0B,0xAD,0xC0,0xFF,0xEE
#elif VARIANT == 6
    0xFE,0xED,0xFA,0xCE,0x47,0x52,0x50,0x34
#elif VARIANT == 7
    0x55,0x89,0xE5,0xEB,0xFE,0x90,0x90
#elif VARIANT == 8
    0xAB,0xAB,0xAB,0xAC
#else
#error Invalid variant
#endif
};

void report_result(const char *path, long result) {
    if (result >= 0) printf("[DETECTED] %s (offset 0x%lx)\n", path, (unsigned long)result);
    else printf("[%s] %s\n", result == -1 ? "clean" : "error", path);
}

int main(int argc, char **argv) {
    int count = argc == 3 && !strcmp(argv[1], "--count");
    if (argc != 2 && !count) {
        fprintf(stderr, "Usage: %s <file|directory> OR --count <file>\n", argv[0]);
        return 1;
    }
    const char *path = argv[argc-1];
    struct stat st;
    if (stat(path, &st)) { perror(path); return 1; }
    const long m = sizeof SIGNATURE;
    if (S_ISDIR(st.st_mode) && !count) {
        long n = scan_dir(path, SIGNATURE, m);
        if (n < 0) { fprintf(stderr, "Cannot scan directory\n"); return 1; }
        printf("Infected files: %ld\n", n);
    } else if (S_ISREG(st.st_mode)) {
        long r = count ? count_sig(path, SIGNATURE, m) : scan_file(path, SIGNATURE, m);
        if (count && r >= 0) printf("Occurrences: %ld\n", r);
        else report_result(path, r);
        if (r == -2) return 1;
    } else { fprintf(stderr, "Expected a regular file\n"); return 1; }
    return 0;
}
```

## sigscan/src/scanner.asm

```asm
bits 64
default rel
global find_sig, scan_file, scan_dir, count_sig
extern report_result
%define BLOCK 65536
%define MAXSIG 256
%define PATH_CAP 4096
%define DIR_CAP 8192

section .bss
; Отдельные буферы: другой вызов scan_file не затирает записи каталога.
file_buf: resb BLOCK + MAXSIG
dir_buf:  resb DIR_CAP
path_buf: resb PATH_CAP

section .text
; rdi = B, rsi = n, rdx = S, rcx = m. Результат: первое i либо -1.
find_sig:
    test rcx, rcx
    jle .miss
    test rsi, rsi
    js .miss
    cmp rsi, rcx
    jb .miss
    sub rsi, rcx                 ; последнее возможное начало
    xor r9d, r9d
.candidate:
    xor r10d, r10d
    lea r8, [rdi+r9]
.compare:
    mov al, [r8+r10]
    cmp al, [rdx+r10]
    jne .next
    inc r10
    cmp r10, rcx
    jb .compare
    mov rax, r9
    ret
.next:
    inc r9
    cmp r9, rsi
    jbe .candidate
.miss:
    mov rax, -1
    ret

; Оба режима используют одно потоковое чтение. Введён лимит m <= MAXSIG.
scan_file:
    xor eax, eax
    jmp stream
count_sig:
    mov eax, 1
stream:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, 24                  ; [rsp] режим, [rsp+8] счётчик, [rsp+16] результат
    mov [rsp], rax
    mov qword [rsp+8], 0
    mov r13, rsi                 ; адрес сигнатуры
    mov r14, rdx                 ; m
    test r14, r14
    jle .fail
    cmp r14, MAXSIG
    ja .fail
    mov eax, 2                   ; open(path,O_RDONLY)
    xor esi, esi
    xor edx, edx
    syscall
    test rax, rax
    js .fail
    mov r12, rax
    xor r15d, r15d               ; начальное смещение окна в файле
    xor ebx, ebx                 ; байтов в окне
.read:
    xor eax, eax                 ; read(fd,buf+хвост,BLOCK)
    mov rdi, r12
    lea rsi, [file_buf]
    add rsi, rbx
    mov edx, BLOCK
    syscall
    cmp rax, -4                  ; EINTR
    je .read
    test rax, rax
    js .ioerror
    jz .end
    add rbx, rax
    xor ebp, ebp                 ; позиция возобновления поиска
.search:
    lea rdi, [file_buf]
    add rdi, rbp
    mov rsi, rbx
    sub rsi, rbp
    mov rdx, r13
    mov rcx, r14
    call find_sig
    test rax, rax
    js .carry
    add rax, rbp
    cmp qword [rsp], 0
    jne .more
    add rax, r15
    jmp .close
.more:
    inc qword [rsp+8]
    lea rbp, [rax+1]             ; учитывать пересекающиеся совпадения
    jmp .search
.carry:
    cmp rbx, r14
    jb .read                     ; короткое чтение, сохраняем всё
    lea rcx, [r14-1]
    sub rbx, rcx
    add r15, rbx
    lea rdi, [file_buf]
    lea rsi, [rdi+rbx]
    mov rbx, rcx
    rep movsb                    ; перенос m-1 последних байтов
    jmp .read
.end:
    mov rax, -1
    cmp qword [rsp], 0
    cmovne rax, [rsp+8]
    jmp .close
.ioerror:
    mov rax, -2
.close:
    mov [rsp+16], rax
    mov rdi, r12
    mov eax, 3
    syscall
    test rax, rax
    js .fail
    mov rax, [rsp+16]
    jmp .done
.fail:
    mov rax, -2
.done:
    add rsp, 24
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret

; Один уровень. rbx = запись, rbp = конец блока, r15 = число файлов с меткой.
scan_dir:
    push rbx
    push rbp
    push r12
    push r13
    push r14
    push r15
    sub rsp, 8
    mov r13, rsi
    mov r14, rdx
    xor r15d, r15d
    lea r8, [path_buf]
    xor ecx, ecx
.prefix:
    cmp ecx, PATH_CAP-2
    jae .bad
    mov al, [rdi+rcx]
    test al, al
    jz .slash
    mov [r8+rcx], al
    inc ecx
    jmp .prefix
.slash:
    test ecx, ecx
    jz .bad
    cmp byte [r8+rcx-1], '/'
    je .open
    mov byte [r8+rcx], '/'
    inc ecx
.open:
    mov [rsp], rcx
    mov eax, 2
    mov esi, 0x10000             ; O_DIRECTORY
    xor edx, edx
    syscall
    test rax, rax
    js .bad
    mov r12, rax
.block:
    mov eax, 217                 ; getdents64
    mov rdi, r12
    lea rsi, [dir_buf]
    mov edx, DIR_CAP
    syscall
    cmp rax, -4
    je .block
    test rax, rax
    js .err
    jz .close
    lea rbx, [dir_buf]
    lea rbp, [rbx+rax]
.entry:
    cmp byte [rbx+18], 8         ; DT_REG
    jne .next
    lea rsi, [rbx+19]
    lea rdi, [path_buf]
    mov rcx, [rsp]
.copy:
    cmp ecx, PATH_CAP
    jae .long
    lodsb
    mov [rdi+rcx], al
    inc ecx
    test al, al
    jnz .copy
    mov rsi, r13
    mov rdx, r14
    call scan_file
    test rax, rax
    js .report
    inc r15
.report:
    lea rdi, [path_buf]
    mov rsi, rax
    call report_result wrt ..plt
    jmp .next
.long:
    lea rdi, [rbx+19]
    mov rsi, -2
    call report_result wrt ..plt
.next:
    movzx eax, word [rbx+16]     ; d_reclen
    add rbx, rax
    cmp rbx, rbp
    jb .entry
    jmp .block
.err:
    mov r15, -1
.close:
    mov rdi, r12
    mov eax, 3
    syscall
    test rax, rax
    js .bad
    mov rax, r15
    jmp .done
.bad:
    mov rax, -1
.done:
    add rsp, 8
    pop r15
    pop r14
    pop r13
    pop r12
    pop rbp
    pop rbx
    ret
section .note.GNU-stack noalloc noexec nowrite progbits
```

## sigscan/test.sh

```bash
#!/bin/bash
set -euo pipefail
bin=$(realpath "$1")
base=$(dirname "$(realpath "$0")")
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
sh "$base/make_testdata.sh" "$2"
actual=$("$bin" testdata)
echo "$actual"
check(){ grep -Fxq "$1" <<<"$actual" || { echo "Missing: $1"; exit 1; }; }
for file in clean.txt random.bin empty.bin partial.bin; do check "[clean] testdata/$file"; done
check '[DETECTED] testdata/exact.bin (offset 0x0)'
check '[DETECTED] testdata/infected.bin (offset 0x1388)'
check '[DETECTED] testdata/tricky.bin (offset 0x4)'
if (( EUID )); then
    check '[error] testdata/noaccess.bin'
    check 'Infected files: 3'
else
    check '[DETECTED] testdata/noaccess.bin (offset 0x0)'
    check 'Infected files: 4'
fi
[[ $(wc -l <<<"$actual") == 9 ]]
"$bin" testdata/sub/hidden.bin | grep -Fx '[DETECTED] testdata/sub/hidden.bin (offset 0x0)'
"$bin" extra/edge.bin | grep -Fx '[DETECTED] extra/edge.bin (offset 0xfffe)'
"$bin" extra/large.bin | grep -Fx '[DETECTED] extra/large.bin (offset 0x500000)'
"$bin" extra/prefix.bin | grep -Fx '[DETECTED] extra/prefix.bin (offset 0x1)'
for pair in extra/multi.bin:3 extra/overlap.bin:2 extra/edge.bin:1 testdata/partial.bin:0; do
    echo "$pair"
    "$bin" --count "${pair%:*}" | grep -Fx "Occurrences: ${pair#*:}"
done
if "$bin" missing 2>/dev/null; then exit 1; fi
mkdir many
for i in {1..400}; do ln testdata/exact.bin many/"$i"; done
"$bin" many | tail -1 | grep -Fx 'Infected files: 400'
echo "PASS variant $2"
```
