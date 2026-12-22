#include "faker_plus.hpp"
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <utility>

namespace faker_plus {
namespace {
using View = std::string_view;
std::string lite() {
    static constexpr View chunks[] = {
#include "lite.inc"
    };
    std::string data;
    for (auto chunk : chunks) data.append(chunk);
    return data;
}

std::vector<View> split(View text, char delimiter) {
    std::vector<View> result;
    for (;;) {
        auto end = text.find(delimiter);
        result.push_back(text.substr(0, end));
        if (end == View::npos) return result;
        text.remove_prefix(end + 1);
    }
}

std::size_t draw(std::mt19937_64& rng, std::size_t n) {
    if (!n) throw std::invalid_argument("No matching names");
    return std::uniform_int_distribution<std::size_t>(0, n - 1)(rng);
}

View render(View entry, bool ascii) {
    auto pos = entry.find('~');
    return ascii && pos != View::npos ? entry.substr(pos + 1) : entry.substr(0, pos);
}
}

Faker::Faker() : Faker(lite()) {}

Faker::Faker(std::string data) : storage_(std::make_shared<const std::string>(std::move(data))) {
    for (auto line : split(*storage_, '\n')) {
        if (!line.empty() && line.back() == '\r') line.remove_suffix(1);
        if (line.empty()) continue;
        auto fields = split(line, '\t');
        if (fields.size() != 5 || fields[0].size() != 2 || fields[4].empty()) {
            throw std::invalid_argument("Malformed locale");
        }
        Row row;
        for (std::size_t i = 0; i < 4; ++i) {
            if (!fields[i+1].empty()) row[i] = split(fields[i+1], '|');
        }
        if (!size(row, Gender::Any) || !rows_.emplace(fields[0], std::move(row)).second) {
            throw std::invalid_argument("Empty or duplicate locale");
        }
    }
    if (rows_.empty()) throw std::invalid_argument("Empty dataset");
}

Faker Faker::load(const std::string& path) {
    std::ifstream file(path, std::ios::binary);
    if (!file) throw std::runtime_error("Cannot read " + path);
    return Faker(std::string(std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>()));
}

std::vector<View> Faker::locales() const {
    std::vector<View> result;
    for (const auto& entry : rows_) result.push_back(entry.first);
    return result;
}

std::size_t Faker::size(const Row& row, Gender gender) {
    if (gender == Gender::Any) return row[0].size() + row[1].size() + row[2].size();
    return row.at(static_cast<std::size_t>(gender) - 1).size();
}

Stats Faker::stats(View code) const {
    Stats s;
    for (const auto& [key, row] : rows_) {
        if (code != Locale::MIXED && code != key) continue;
        s.male += row[0].size();
        s.female += row[1].size();
        s.unisex += row[2].size();
        s.last += row[3].size();
    }
    if (!s.last) throw std::invalid_argument("Unknown locale");
    s.first = s.male + s.female + s.unisex;
    return s;
}

const Faker::Row& Faker::select(View code, Gender gender, Random& rng) const {
    if (code != Locale::MIXED) {
        auto found = rows_.find(code);
        if (found == rows_.end() || !size(found->second, gender)) {
            throw std::invalid_argument("Unavailable locale or gender");
        }
        return found->second;
    }
    std::vector<const Row*> eligible;
    for (const auto& entry : rows_) if (size(entry.second, gender)) eligible.push_back(&entry.second);
    return *eligible[draw(rng, eligible.size())];
}

View Faker::first(const Row& row, Gender gender, bool ascii, Random& rng) {
    auto offset = draw(rng, size(row, gender));
    auto group = gender == Gender::Any ? 0u : static_cast<unsigned>(gender) - 1;
    while (offset >= row[group].size()) offset -= row[group++].size();
    return render(row[group][offset], ascii);
}

View Faker::last(const Row& row, bool ascii, Random& rng) {
    return render(row[3][draw(rng, row[3].size())], ascii);
}

View Faker::first_name(View code, Gender gender, bool ascii) {
    return first(select(code, gender, rng_), gender, ascii, rng_);
}

View Faker::last_name(View code, bool ascii) {
    return last(select(code, Gender::Any, rng_), ascii, rng_);
}

std::string Faker::full_name(View code, Gender gender, bool ascii) {
    const auto& row = select(code, gender, rng_);
    std::string result(first(row, gender, ascii, rng_));
    result += ' ';
    result.append(last(row, ascii, rng_));
    return result;
}
}
