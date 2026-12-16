# Исходный код
Полный проект с исходными путями и тестами — в [project.zip](project.zip).

## build.bat

```batch
@echo off
where cl >nul 2>nul
if errorlevel 1 (
  set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
  if exist "%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" (
    for /f "usebackq tokens=*" %%I in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do call "%%I\VC\Auxiliary\Build\vcvars64.bat"
  )
)
where cl >nul 2>nul || (echo Run in x64 Native Tools Command Prompt for VS & exit /b 1)
cd /d "%~dp0"
cl /nologo /utf-8 /EHsc /std:c++17 /W3 main.cpp /Fe:program.exe
```

## main.cpp

```cpp
// Итоговая программа практикума: бинарное дерево поиска.
// Читает числа из input.bin (разделитель '|'), строит BST,
// пишет в result.txt суммы левого и правого поддеревьев корня.
#include <iostream>
#include <fstream>
#include <string>
#include <vector>
#include <stdexcept>
#include <climits>
#ifdef _WIN32
#include <windows.h>
#endif

using namespace std;

struct Node {
    int value;
    Node* left;
    Node* right;
    explicit Node(int v) {
        value = v;
        left = nullptr;
        right = nullptr;
    }
};

// проверка что символ цифра
bool isDigit(char c) {
    return c >= '0' && c <= '9';
}

// строгое преобразование одного элемента в int
int parseNumber(const string& token, size_t position) {
    if (token.empty()) {
        throw runtime_error("Ошибка в элементе №" + to_string(position) + ": пустой элемент.");
    }
    size_t start = 0;
    if (token[0] == '+' || token[0] == '-') {
        start = 1;
    }
    if (start == token.size()) {
        throw runtime_error("Ошибка в элементе №" + to_string(position) + ": после знака нет цифр.");
    }
    for (size_t i = start; i < token.size(); i++) {
        if (!isDigit(token[i])) {
            throw runtime_error("Ошибка в элементе №" + to_string(position) + ": недопустимый символ.");
        }
    }
    // проверяем диапазон int вручную, чтобы не полагаться на исключения stoi
    long long value = 0;
    for (size_t i = start; i < token.size(); i++) {
        value = value * 10 + (token[i] - '0');
        if (value > (token[0] == '-' ? -(long long)INT_MIN : INT_MAX)) {
            throw runtime_error("Ошибка в элементе №" + to_string(position) + ": число выходит за диапазон int.");
        }
    }
    if (token[0] == '-') value = -value;
    return (int)value;
}

// чтение всего файла посимвольно в бинарном режиме
string readTextFile(const string& filename) {
    ifstream file(filename, ios::binary);
    if (!file.is_open()) {
        throw runtime_error("Ошибка открытия входного файла: " + filename);
    }
    string data;
    char c;
    while (file.get(c)) {
        data.push_back(c);
    }
    if (file.bad() || !file.eof()) throw runtime_error("Ошибка чтения: " + filename);
    return data;
}

// разбиваем строку по '|' и проверяем каждый элемент
vector<int> parseSequence(const string& data) {
    vector<int> values;
    if (data.empty()) return values;
    size_t start = 0;
    size_t position = 1;
    while (true) {
        size_t sep = data.find('|', start);
        string token;
        if (sep == string::npos) {
            token = data.substr(start);
        } else {
            token = data.substr(start, sep - start);
        }
        values.push_back(parseNumber(token, position));
        if (sep == string::npos) break;
        start = sep + 1;
        position++;
    }
    return values;
}

vector<int> readNumbers(const string& filename) {
    return parseSequence(readTextFile(filename));
}

// Равные ключи идут вправо. Итеративная вставка работает и для длинной цепочки.
void insertNode(Node*& root, int value) {
    Node** link = &root;
    while (*link) {
        Node* cur = *link;
        link = value < cur->value ? &cur->left : &cur->right;
    }
    *link = new Node(value);
}

// Повороты освобождают дерево без рекурсии и без выделения памяти при ошибке.
void destroyTree(Node* root) {
    while (root) {
        if (root->left) {
            Node* child = root->left;
            root->left = child->right;
            child->right = root;
            root = child;
        } else {
            Node* next = root->right;
            delete root;
            root = next;
        }
    }
}

Node* buildTree(const vector<int>& values) {
    Node* root = nullptr;
    try {
        for (int v : values) insertNode(root, v);
    } catch (...) {
        destroyTree(root);
        throw;
    }
    return root;
}

long long sumSubtree(const Node* root) {
    long long sum = 0;
    vector<const Node*> stack;
    if (root) stack.push_back(root);
    while (!stack.empty()) {
        const Node* node = stack.back();
        stack.pop_back();
        const long long v = static_cast<long long>(node->value);
        if ((v > 0 && sum > LLONG_MAX - v) || (v < 0 && sum < LLONG_MIN - v))
            throw overflow_error("Переполнение суммы");
        sum += v;
        if (node->left) stack.push_back(node->left);
        if (node->right) stack.push_back(node->right);
    }
    return sum;
}

void writeResults(const string& filename, long long leftSum, long long rightSum) {
    ofstream file(filename, ios::binary | ios::trunc);
    if (!file.is_open()) {
        throw runtime_error("Ошибка открытия выходного файла: " + filename);
    }
    file << "left_sum=" << leftSum << "\n" << "right_sum=" << rightSum;
    file.close();
    if (!file) throw runtime_error("Ошибка записи: " + filename);
}

int main(int argc, char* argv[]) {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
#endif
    if (argc != 1 && argc != 3) {
        cerr << "Usage: program [input.bin result.txt]\n";
        return 1;
    }
    Node* root = nullptr;
    try {
        root = buildTree(readNumbers(argc == 1 ? "input.bin" : argv[1]));
        if (!root) cout << "Входной файл пуст. Дерево отсутствует.\n";
        const long long left = sumSubtree(root ? root->left : nullptr);
        const long long right = sumSubtree(root ? root->right : nullptr);
        writeResults(argc == 1 ? "result.txt" : argv[2], left, right);
        cout << "left_sum=" << left << "\nright_sum=" << right << "\n";
        destroyTree(root);
        return 0;
    } catch (const exception& e) {
        destroyTree(root);
        cerr << e.what() << "\n";
        return 1;
    }
}
```

## practicum/improved.cpp

```cpp
#include <cstddef>
#include <exception>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
struct Node {
int value;
Node* left;
Node* right;
explicit Node(int number)
: value(number),
left(nullptr),
right(nullptr) {}
};
bool isDigit(char symbol) {
return symbol >= '0' && symbol <= '9';
}
std::runtime_error tokenError(
std::size_t position,
const std::string& reason
) {
return std::runtime_error(
std::string("Ошибка в элементе №")
+ std::to_string(position)
+ ": " + reason + "."
);
}
int parseNumber(
const std::string& token,
std::size_t position
) {
if (token.empty()) {
throw tokenError(position, "пустой элемент");
}
std::size_t start = 0;
if (token[0] == '+' || token[0] == '-') {
start = 1;
}
if (start == token.size()) {
throw tokenError(
position,
"после знака нет цифр"
);
}
for (std::size_t i = start; i < token.size(); ++i) {
if (!isDigit(token[i])) {
throw tokenError(
position,
std::string("недопустимый символ в позиции ")
+ std::to_string(i + 1)
);
}
}
std::size_t processed = 0;
int value = 0;
try {
value = std::stoi(token, &processed, 10);
} catch (const std::invalid_argument&) {
throw tokenError(
position,
"невозможно преобразовать в число"
);
} catch (const std::out_of_range&) {
throw tokenError(
position,
"число выходит за диапазон int"
);
}
if (processed != token.size()) {
throw tokenError(
position,
"число преобразовано не полностью"
);
}
return value;
}
std::string readTextFile(const std::string& filename) {
std::ifstream file(filename, std::ios::binary);
if (!file.is_open()) {
throw std::runtime_error(
"Ошибка открытия входного файла: " + filename
);
}
std::string data;
char symbol = '\0';
while (file.get(symbol)) {
data.push_back(symbol);
}
if (file.bad() || !file.eof()) {
throw std::runtime_error(
"Ошибка чтения файла: " + filename
);
}
return data;
}
std::vector<int> parseSequence(const std::string& data) {
std::vector<int> values;
if (data.empty()) {
return values;
}
std::size_t start = 0;
std::size_t position = 1;
while (true) {
const std::size_t separator = data.find('|', start);
const std::size_t length =
separator == std::string::npos
? std::string::npos
: separator - start;
const std::string token = data.substr(start, length);
values.push_back(parseNumber(token, position));
if (separator == std::string::npos) {
break;
}
start = separator + 1;
++position;
}
return values;
}
void insertNode(Node*& root, int value) {
if (root == nullptr) {
root = new Node(value);
return;
}
if (value < root->value) {
insertNode(root->left, value);
} else {
insertNode(root->right, value);
}
}
void destroyTree(Node* root) noexcept {
if (root == nullptr) {
return;
}
destroyTree(root->left);
destroyTree(root->right);
delete root;
}
Node* buildTree(const std::vector<int>& values) {
Node* root = nullptr;
try {
for (int value : values) {
insertNode(root, value);
}
} catch (...) {
destroyTree(root);
throw;
}
return root;
}
long long checkedAdd(long long a, long long b) {
constexpr long long minimum =
std::numeric_limits<long long>::min();
constexpr long long maximum =
std::numeric_limits<long long>::max();
if (b > 0 && a > maximum - b) {
throw std::overflow_error("Sum is too large");
}
if (b < 0 && a < minimum - b) {
throw std::overflow_error("Sum is too small");
}
return a + b;
}
long long sumSubtree(const Node* root) {
if (root == nullptr) {
return 0;
}
const long long leftSum = sumSubtree(root->left);
const long long rightSum = sumSubtree(root->right);
return checkedAdd(
checkedAdd(
static_cast<long long>(root->value),
leftSum
),
rightSum
);
}
void writeResults(
const std::string& filename,
long long leftSum,
long long rightSum
) {
std::ofstream file(
filename,
std::ios::binary | std::ios::trunc
);
if (!file.is_open()) {
throw std::runtime_error(
"Ошибка открытия выходного файла: " + filename
);
}
file << "left_sum=" << leftSum
<< '\n'
<< "right_sum=" << rightSum;
if (!file) {
throw std::runtime_error(
"Ошибка записи в файл: " + filename
);
}
file.close();
if (!file) {
throw std::runtime_error(
"Ошибка закрытия выходного файла: " + filename
);
}
}

#include <optional>
void insertNodeIterative(Node*& root, int value) {
Node** link = &root;

while (*link != nullptr) {
Node* current = *link;

if (value < current->value) {
link = &current->left;
} else {
link = &current->right;
}
}

*link = new Node(value);
}

bool sameTree(const Node* first, const Node* second) {
if (first == nullptr || second == nullptr) {
return first == second;
}

return first->value == second->value
&& sameTree(first->left, second->left)
&& sameTree(first->right, second->right);
}

long long sumSubtreeIterative(const Node* root) {
std::vector<const Node*> pending;

if (root != nullptr) {
pending.push_back(root);
}

long long sum = 0;

while (!pending.empty()) {
const Node* current = pending.back();
pending.pop_back();

sum = checkedAdd(sum, current->value);

if (current->right != nullptr) {
pending.push_back(current->right);
}

if (current->left != nullptr) {
pending.push_back(current->left);
}
}

return sum;
}

bool isValidBst(
const Node* root,
std::optional<int> lower = std::nullopt,


std::optional<int> upper = std::nullopt
) {
if (root == nullptr) {
return true;
}

if (lower.has_value() && root->value < *lower) {
return false;
}

if (upper.has_value() && root->value >= *upper) {
return false;
}

return isValidBst(
root->left,
lower,
std::optional<int>{root->value}
) && isValidBst(
root->right,
std::optional<int>{root->value},
upper
);
}

void destroyTreeIterative(Node*& root) noexcept {
while (root != nullptr) {
if (root->left != nullptr) {
Node* left = root->left;

root->left = left->right;


left->right = root;
root = left;
} else {
Node* right = root->right;

delete root;
root = right;
}
}
}

Node* buildTreeFromFile(const std::string& filename) {
std::ifstream file(filename, std::ios::binary);

if (!file.is_open()) {
throw std::runtime_error(
"Ошибка открытия входного файла: " + filename
);
}

Node* root = nullptr;
std::string token;
std::size_t position = 1;
bool sawAnyCharacter = false;
char symbol = '\0';

try {
while (file.get(symbol)) {
sawAnyCharacter = true;

if (symbol == '|') {
const int value = parseNumber(token, position);
insertNodeIterative(root, value);

token.clear();
++position;
} else {


token.push_back(symbol);
}
}

if (file.bad() || !file.eof()) {
throw std::runtime_error(
"Ошибка чтения файла: " + filename
);
}

if (sawAnyCharacter) {
const int value = parseNumber(token, position);
insertNodeIterative(root, value);
}

return root;
} catch (...) {
destroyTreeIterative(root);
throw;
}
}
int main(int argc,char** argv) {
 if(argc!=3){std::cerr<<"Usage: improved input.txt output.txt\n";return 1;}
 Node* root=nullptr;
 try {root=buildTreeFromFile(argv[1]);writeResults(argv[2],root?sumSubtreeIterative(root->left):0,root?sumSubtreeIterative(root->right):0);destroyTreeIterative(root);return 0;}
 catch(const std::exception& e){destroyTreeIterative(root);std::cerr<<e.what()<<'\n';return 1;}
}
```

## practicum/main.cpp

```cpp
#include <cstddef>
#include <exception>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
struct Node {
int value;
Node* left;
Node* right;
explicit Node(int number)
: value(number),
left(nullptr),
right(nullptr) {}
};
bool isDigit(char symbol) {
return symbol >= '0' && symbol <= '9';
}
std::runtime_error tokenError(
std::size_t position,
const std::string& reason
) {
return std::runtime_error(
std::string("Ошибка в элементе №")
+ std::to_string(position)
+ ": " + reason + "."
);
}
int parseNumber(
const std::string& token,
std::size_t position
) {
if (token.empty()) {
throw tokenError(position, "пустой элемент");
}
std::size_t start = 0;
if (token[0] == '+' || token[0] == '-') {
start = 1;
}
if (start == token.size()) {
throw tokenError(
position,
"после знака нет цифр"
);
}
for (std::size_t i = start; i < token.size(); ++i) {
if (!isDigit(token[i])) {
throw tokenError(
position,
std::string("недопустимый символ в позиции ")
+ std::to_string(i + 1)
);
}
}
std::size_t processed = 0;
int value = 0;
try {
value = std::stoi(token, &processed, 10);
} catch (const std::invalid_argument&) {
throw tokenError(
position,
"невозможно преобразовать в число"
);
} catch (const std::out_of_range&) {
throw tokenError(
position,
"число выходит за диапазон int"
);
}
if (processed != token.size()) {
throw tokenError(
position,
"число преобразовано не полностью"
);
}
return value;
}
std::string readTextFile(const std::string& filename) {
std::ifstream file(filename, std::ios::binary);
if (!file.is_open()) {
throw std::runtime_error(
"Ошибка открытия входного файла: " + filename
);
}
std::string data;
char symbol = '\0';
while (file.get(symbol)) {
data.push_back(symbol);
}
if (file.bad() || !file.eof()) {
throw std::runtime_error(
"Ошибка чтения файла: " + filename
);
}
return data;
}
std::vector<int> parseSequence(const std::string& data) {
std::vector<int> values;
if (data.empty()) {
return values;
}
std::size_t start = 0;
std::size_t position = 1;
while (true) {
const std::size_t separator = data.find('|', start);
const std::size_t length =
separator == std::string::npos
? std::string::npos
: separator - start;
const std::string token = data.substr(start, length);
values.push_back(parseNumber(token, position));
if (separator == std::string::npos) {
break;
}
start = separator + 1;
++position;
}
return values;
}
void insertNode(Node*& root, int value) {
if (root == nullptr) {
root = new Node(value);
return;
}
if (value < root->value) {
insertNode(root->left, value);
} else {
insertNode(root->right, value);
}
}
void destroyTree(Node* root) noexcept {
if (root == nullptr) {
return;
}
destroyTree(root->left);
destroyTree(root->right);
delete root;
}
Node* buildTree(const std::vector<int>& values) {
Node* root = nullptr;
try {
for (int value : values) {
insertNode(root, value);
}
} catch (...) {
destroyTree(root);
throw;
}
return root;
}
long long checkedAdd(long long a, long long b) {
constexpr long long minimum =
std::numeric_limits<long long>::min();
constexpr long long maximum =
std::numeric_limits<long long>::max();
if (b > 0 && a > maximum - b) {
throw std::overflow_error("Sum is too large");
}
if (b < 0 && a < minimum - b) {
throw std::overflow_error("Sum is too small");
}
return a + b;
}
long long sumSubtree(const Node* root) {
if (root == nullptr) {
return 0;
}
const long long leftSum = sumSubtree(root->left);
const long long rightSum = sumSubtree(root->right);
return checkedAdd(
checkedAdd(
static_cast<long long>(root->value),
leftSum
),
rightSum
);
}
void writeResults(
const std::string& filename,
long long leftSum,
long long rightSum
) {
std::ofstream file(
filename,
std::ios::binary | std::ios::trunc
);
if (!file.is_open()) {
throw std::runtime_error(
"Ошибка открытия выходного файла: " + filename
);
}
file << "left_sum=" << leftSum
<< '\n'
<< "right_sum=" << rightSum;
if (!file) {
throw std::runtime_error(
"Ошибка записи в файл: " + filename
);
}
file.close();
if (!file) {
throw std::runtime_error(
"Ошибка закрытия выходного файла: " + filename
);
}
}
int main(int argc, char* argv[]) {
if (argc != 3) {
std::cerr
<< "Usage: program input.txt output.txt\n";
return 1;
}
Node* root = nullptr;
try {
const std::string data = readTextFile(argv[1]);
const std::vector<int> values = parseSequence(data);
root = buildTree(values);
long long leftSum = 0;
long long rightSum = 0;
if (root != nullptr) {
leftSum = sumSubtree(root->left);
rightSum = sumSubtree(root->right);
}
writeResults(argv[2], leftSum, rightSum);
destroyTree(root);
root = nullptr;
return 0;
} catch (const std::exception& error) {
destroyTree(root);
root = nullptr;
std::cerr << error.what() << '\n';
return 1;
} catch (...) {
destroyTree(root);
root = nullptr;
std::cerr << "Unknown error\n";
return 1;
}
}
```

## practicum/test_improved.cpp

```cpp
#include <cstddef>
#include <exception>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
struct Node {
int value;
Node* left;
Node* right;
explicit Node(int number)
: value(number),
left(nullptr),
right(nullptr) {}
};
bool isDigit(char symbol) {
return symbol >= '0' && symbol <= '9';
}
std::runtime_error tokenError(
std::size_t position,
const std::string& reason
) {
return std::runtime_error(
std::string("Ошибка в элементе №")
+ std::to_string(position)
+ ": " + reason + "."
);
}
int parseNumber(
const std::string& token,
std::size_t position
) {
if (token.empty()) {
throw tokenError(position, "пустой элемент");
}
std::size_t start = 0;
if (token[0] == '+' || token[0] == '-') {
start = 1;
}
if (start == token.size()) {
throw tokenError(
position,
"после знака нет цифр"
);
}
for (std::size_t i = start; i < token.size(); ++i) {
if (!isDigit(token[i])) {
throw tokenError(
position,
std::string("недопустимый символ в позиции ")
+ std::to_string(i + 1)
);
}
}
std::size_t processed = 0;
int value = 0;
try {
value = std::stoi(token, &processed, 10);
} catch (const std::invalid_argument&) {
throw tokenError(
position,
"невозможно преобразовать в число"
);
} catch (const std::out_of_range&) {
throw tokenError(
position,
"число выходит за диапазон int"
);
}
if (processed != token.size()) {
throw tokenError(
position,
"число преобразовано не полностью"
);
}
return value;
}
std::string readTextFile(const std::string& filename) {
std::ifstream file(filename, std::ios::binary);
if (!file.is_open()) {
throw std::runtime_error(
"Ошибка открытия входного файла: " + filename
);
}
std::string data;
char symbol = '\0';
while (file.get(symbol)) {
data.push_back(symbol);
}
if (file.bad() || !file.eof()) {
throw std::runtime_error(
"Ошибка чтения файла: " + filename
);
}
return data;
}
std::vector<int> parseSequence(const std::string& data) {
std::vector<int> values;
if (data.empty()) {
return values;
}
std::size_t start = 0;
std::size_t position = 1;
while (true) {
const std::size_t separator = data.find('|', start);
const std::size_t length =
separator == std::string::npos
? std::string::npos
: separator - start;
const std::string token = data.substr(start, length);
values.push_back(parseNumber(token, position));
if (separator == std::string::npos) {
break;
}
start = separator + 1;
++position;
}
return values;
}
void insertNode(Node*& root, int value) {
if (root == nullptr) {
root = new Node(value);
return;
}
if (value < root->value) {
insertNode(root->left, value);
} else {
insertNode(root->right, value);
}
}
void destroyTree(Node* root) noexcept {
if (root == nullptr) {
return;
}
destroyTree(root->left);
destroyTree(root->right);
delete root;
}
Node* buildTree(const std::vector<int>& values) {
Node* root = nullptr;
try {
for (int value : values) {
insertNode(root, value);
}
} catch (...) {
destroyTree(root);
throw;
}
return root;
}
long long checkedAdd(long long a, long long b) {
constexpr long long minimum =
std::numeric_limits<long long>::min();
constexpr long long maximum =
std::numeric_limits<long long>::max();
if (b > 0 && a > maximum - b) {
throw std::overflow_error("Sum is too large");
}
if (b < 0 && a < minimum - b) {
throw std::overflow_error("Sum is too small");
}
return a + b;
}
long long sumSubtree(const Node* root) {
if (root == nullptr) {
return 0;
}
const long long leftSum = sumSubtree(root->left);
const long long rightSum = sumSubtree(root->right);
return checkedAdd(
checkedAdd(
static_cast<long long>(root->value),
leftSum
),
rightSum
);
}
void writeResults(
const std::string& filename,
long long leftSum,
long long rightSum
) {
std::ofstream file(
filename,
std::ios::binary | std::ios::trunc
);
if (!file.is_open()) {
throw std::runtime_error(
"Ошибка открытия выходного файла: " + filename
);
}
file << "left_sum=" << leftSum
<< '\n'
<< "right_sum=" << rightSum;
if (!file) {
throw std::runtime_error(
"Ошибка записи в файл: " + filename
);
}
file.close();
if (!file) {
throw std::runtime_error(
"Ошибка закрытия выходного файла: " + filename
);
}
}

#include <optional>
void insertNodeIterative(Node*& root, int value) {
Node** link = &root;

while (*link != nullptr) {
Node* current = *link;

if (value < current->value) {
link = &current->left;
} else {
link = &current->right;
}
}

*link = new Node(value);
}

bool sameTree(const Node* first, const Node* second) {
if (first == nullptr || second == nullptr) {
return first == second;
}

return first->value == second->value
&& sameTree(first->left, second->left)
&& sameTree(first->right, second->right);
}

long long sumSubtreeIterative(const Node* root) {
std::vector<const Node*> pending;

if (root != nullptr) {
pending.push_back(root);
}

long long sum = 0;

while (!pending.empty()) {
const Node* current = pending.back();
pending.pop_back();

sum = checkedAdd(sum, current->value);

if (current->right != nullptr) {
pending.push_back(current->right);
}

if (current->left != nullptr) {
pending.push_back(current->left);
}
}

return sum;
}

bool isValidBst(
const Node* root,
std::optional<int> lower = std::nullopt,


std::optional<int> upper = std::nullopt
) {
if (root == nullptr) {
return true;
}

if (lower.has_value() && root->value < *lower) {
return false;
}

if (upper.has_value() && root->value >= *upper) {
return false;
}

return isValidBst(
root->left,
lower,
std::optional<int>{root->value}
) && isValidBst(
root->right,
std::optional<int>{root->value},
upper
);
}

void destroyTreeIterative(Node*& root) noexcept {
while (root != nullptr) {
if (root->left != nullptr) {
Node* left = root->left;

root->left = left->right;


left->right = root;
root = left;
} else {
Node* right = root->right;

delete root;
root = right;
}
}
}

Node* buildTreeFromFile(const std::string& filename) {
std::ifstream file(filename, std::ios::binary);

if (!file.is_open()) {
throw std::runtime_error(
"Ошибка открытия входного файла: " + filename
);
}

Node* root = nullptr;
std::string token;
std::size_t position = 1;
bool sawAnyCharacter = false;
char symbol = '\0';

try {
while (file.get(symbol)) {
sawAnyCharacter = true;

if (symbol == '|') {
const int value = parseNumber(token, position);
insertNodeIterative(root, value);

token.clear();
++position;
} else {


token.push_back(symbol);
}
}

if (file.bad() || !file.eof()) {
throw std::runtime_error(
"Ошибка чтения файла: " + filename
);
}

if (sawAnyCharacter) {
const int value = parseNumber(token, position);
insertNodeIterative(root, value);
}

return root;
} catch (...) {
destroyTreeIterative(root);
throw;
}
}
int main(){
 int n=0; auto check=[&](bool ok,const char* s){if(!ok)throw std::logic_error(s);++n;std::cout<<"OK "<<s<<'\n';};
 for(auto s:{"0","-42","+17","0012"})check(parseNumber(s,1)==std::stoi(s),s);
 for(auto s:{"","+","-","12abc"," 12","12 ","1.5","2\n","999999999999999999999"}){bool bad=false;try{parseNumber(s,2);}catch(const std::runtime_error& e){bad=std::string(e.what()).find("№2:")!=std::string::npos;}check(bad,"invalid token");}
 std::vector<int> v{8,3,10,1,6,14,4,7,13,8};Node* a=buildTree(v);Node* b=nullptr;for(int x:v)insertNodeIterative(b,x);check(sameTree(a,b),"same tree");check(isValidBst(b),"invariant");check(sumSubtree(a)==sumSubtreeIterative(b),"sum");destroyTree(a);destroyTreeIterative(b);check(b==nullptr,"cleanup");
 Node wrong(5), child(5);wrong.left=&child;check(!isValidBst(&wrong),"invalid duplicate left");
 bool overflow=false;try{checkedAdd(std::numeric_limits<long long>::max(),1);}catch(const std::overflow_error&){overflow=true;}check(overflow,"overflow");
 std::ofstream("stream_test.txt")<<"8|3|10|1|6|14|4|7|13";b=buildTreeFromFile("stream_test.txt");check(sumSubtreeIterative(b->left)==21 && sumSubtreeIterative(b->right)==37,"stream sums");destroyTreeIterative(b);
 std::cout<<n<<" checks passed\n";
}
```

## practicum/verify_all.py

```python
"""Portable checks of the practicum's 70 demonstrations and tasks 10–11."""
import concurrent.futures
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
CXX = os.environ.get("CXX", "g++")
INPUTS = {"1.1": "7 -3\n", "1.5": "4 -2 0 -7 0\n", "1.6": "1 2 0\n", "4.1": "3 1 2 3\n"}

def checked(args, **kw):
    return subprocess.run(args, text=True, capture_output=True, timeout=60, **kw)

def exercise(source, work):
    name = source.stem
    folder = work / name
    folder.mkdir()
    shutil.copyfile(ROOT / "input.txt", folder / "input.txt")
    exe = folder / "program"
    if os.name == "nt":
        exe = exe.with_suffix(".exe")
    p = checked([CXX, "-std=c++17", "-Wall", "-Wextra", "-Wpedantic", str(source), "-o", str(exe)])
    if p.returncode:
        raise RuntimeError(f"{name}: compilation failed\n{p.stderr}")
    p = checked([str(exe)], input=INPUTS.get(name, ""), cwd=folder)
    expected = 1 if name == "5.1" else 0
    if p.returncode != expected:
        raise RuntimeError(f"{name}: expected exit {expected}, got {p.returncode}\n{p.stdout}\n{p.stderr}")
    return name

def main():
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        sources = sorted((ROOT / "standalone").glob("*.cpp"), key=lambda p: tuple(map(int,p.stem.split("."))))
        assert len(sources) == 70
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
            for name in pool.map(lambda source: exercise(source, work), sources):
                print("PASS exercise", name, flush=True)
        for name in ("main", "improved", "test_improved"):
            exe = work / (name + (".exe" if os.name == "nt" else ""))
            p = checked([CXX, "-std=c++17", "-Wall", "-Wextra", "-Wpedantic", str(ROOT / (name+".cpp")), "-o", str(exe)])
            if p.returncode:
                raise RuntimeError(p.stderr)
            if name == "test_improved":
                p = checked([str(exe)], cwd=work)
                assert p.returncode == 0, p.stderr
                print(p.stdout.strip())
            else:
                result = work / (name+".txt")
                p = checked([str(exe), str(ROOT / "input.txt"), str(result)], cwd=work)
                assert p.returncode == 0, p.stderr
                assert result.read_text().strip() == "left_sum=21\nright_sum=37"
                print("PASS", name, "left_sum=21 right_sum=37")
        print("70/70 exercises, task 10 and task 11 PASS")

if __name__ == "__main__":
    main()
```

## verify.py

```python
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import os
import sys
os.chdir(Path(__file__).resolve().parent)
exe = Path(sys.argv[1] if len(sys.argv)>1 else ('program.exe' if os.name=='nt' else 'program')).resolve()
def test(args,rc):
    t=run([str(exe),*args],capture_output=True,encoding='utf8',timeout=10)
    assert t.returncode==rc,(args,t.stderr)
    return t.stdout+t.stderr
with TemporaryDirectory() as temp:
    src,out=Path(temp)/'in',Path(temp)/'out'
    assert 'right_sum=37' in test([],0)
    print('PASS default input.bin -> result.txt')
    good=['','5','5|3|7','5|5|5','0|-2|+3|-2|0','1|2|3|4|5','5|4|3|2|1','8|3|10|1|6|14|4|7|13','8|3|10|1|6|14|4|7|13|8','0|-2147483648|2147483647','1|2147483647|2147483647']
    good += [f.read_text() for f in Path("tests").glob("*.txt") if not f.name.startswith("err")]
    for data in dict.fromkeys(good):
        src.write_bytes(data.encode())
        nums=list(map(int,data.split('|'))) if data else []
        l=sum(n for n in nums[1:] if n<nums[0])
        r=sum(n for n in nums[1:] if n>=nums[0])
        want=f'left_sum={l}\nright_sum={r}'
        text=test([src,out],0)
        assert out.read_text().strip()==want and want in text
        if not data: assert 'отсутствует' in text
        print('PASS',repr(data),l,r)
    for data,pos in [('|1',1),('1|',2),('1||2',2),('1|+|2',2),('1|2a|3',2),('1| 2|3',2),('1|2.5|3',2),('1|2\n',2),('2147483648',1),('-2147483649',1),('2|3|-',3)]:
        src.write_bytes(data.encode())
        text=test([src,out],1)
        assert f'№{pos}:' in text and out.read_text().strip()==want
        print('PASS',repr(data),text.strip())
    print('PASS',test([src.with_name('none'),out],1).strip())
    src.write_bytes(b'1')
    print('PASS',test([src,out/'none'],1).strip())
    src.write_bytes('|'.join(map(str,range(12000))).encode())
    assert 'right_sum=71994000' in test([src,out],0)
    print('PASS 12000 sorted nodes, right_sum=71994000')
```
