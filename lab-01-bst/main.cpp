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
