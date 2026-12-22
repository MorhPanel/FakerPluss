#pragma once
#include "locales.hpp"
#include <array>
#include <cstdint>
#include <map>
#include <memory>
#include <optional>
#include <random>
#include <string>
#include <string_view>
#include <vector>

namespace faker_plus {
enum class Gender { Any, Male, Female, Unisex };

struct Stats {
    std::size_t male{}, female{}, unisex{}, first{}, last{};
};

class Faker {
public:
    Faker();
    explicit Faker(std::string data);
    static Faker load(const std::string& path);
    std::vector<std::string_view> locales() const;
    Stats stats(std::string_view code = Locale::MIXED) const;
    std::string_view first_name(std::string_view code = Locale::MIXED, Gender gender = Gender::Any, bool ascii = false);
    std::string_view last_name(std::string_view code = Locale::MIXED, bool ascii = false);
    std::string full_name(std::string_view code = Locale::MIXED, Gender gender = Gender::Any, bool ascii = false);

private:
    using Row = std::array<std::vector<std::string_view>, 4>;
    using Random = std::mt19937_64;
    std::shared_ptr<const std::string> storage_;
    std::map<std::string_view, Row> rows_;
    Random rng_{std::random_device{}()};
    static std::size_t size(const Row& row, Gender gender);
    const Row& select(std::string_view code, Gender gender, Random& rng) const;
    static std::string_view first(const Row& row, Gender gender, bool ascii, Random& rng);
    static std::string_view last(const Row& row, bool ascii, Random& rng);
};
}
