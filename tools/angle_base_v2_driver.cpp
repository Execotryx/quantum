// Project serial adapter for the MIT Polytof BASE scheme of Kirill Khoruzhii.
// The factor search follows the GF(2) method of Khoruzhii, Gelß and Pokutta.
#include <algorithm>
#include <array>
#include <bit>
#include <charconv>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <tuple>
#include <utility>
#include <vector>

#include "cpd/base/scheme.h"

#if !defined(BASE) || VEC_WORDS != 2
#error "ANGLE BASE v2 requires the general BASE variant and two 64-bit limbs"
#endif

// OpenSSL 3 public one-shot ABI. Bind the actual ELF library in the build receipt.
extern "C" unsigned char* SHA256(const unsigned char*, std::size_t, unsigned char*);

namespace {
using U8 = std::uint8_t;
using U64Local = std::uint64_t;
using Bytes = std::vector<U8>;
using Word = std::array<U64Local, 2>;
using Term = std::array<U64Local, 4>;
using Terms = std::vector<Term>;
using Digest = std::array<unsigned char, 32>;
namespace fs = std::filesystem;

constexpr std::array<int, 3> dims{63, 31, 95};
constexpr int tensor_rows = dims[0] * dims[1];
constexpr unsigned seed = 20261212;
constexpr unsigned last_epoch = 100000;
constexpr unsigned snapshots = 64;
constexpr unsigned capacity = 4096;
constexpr std::size_t header_bytes = 20;
constexpr std::string_view identity =
    "ANGLE_BASE_V2 0dcac107d15adc34dc646242d222f21ae7d32699 BASE VEC_WORDS=2 SHA256 GF2";
constexpr std::string_view mixed_magic = "ABV2T001";
constexpr std::string_view factor_magic = "ABV2F001";
constexpr std::string_view move_magic = "ABV2M001";

enum : U8 { flip_op = 1, reduce_op = 2, plus_op = 3 };
enum : U8 { no_change = 0, accepted = 1, capacity_refused = 2 };

bool term_order(const Term& a, const Term& b) {
    // Compare positive compact low, high, and full output integers.
    return std::tie(a[0], a[1], a[3], a[2]) < std::tie(b[0], b[1], b[3], b[2]);
}

unsigned decimal(std::string_view text) {
    unsigned number = 0;
    const auto [end, error] = std::from_chars(text.data(), text.data() + text.size(), number);
    if (error != std::errc{} || end != text.data() + text.size()) {
        throw std::invalid_argument("Expected a complete unsigned decimal integer");
    }
    return number;
}

void append(Bytes& data, U64Local value, unsigned width) {
    for (unsigned byte = 0; byte < width; ++byte) {
        data.push_back(static_cast<U8>(value >> (byte * 8)));
    }
}

U64Local read_word(const Bytes& data, std::size_t offset, unsigned width) {
    U64Local value = 0;
    for (unsigned byte = 0; byte < width; ++byte) {
        value |= static_cast<U64Local>(data.at(offset + byte)) << (byte * 8);
    }
    return value;
}

Bytes read_file(const fs::path& path, std::size_t limit) {
    if (!fs::is_regular_file(fs::symlink_status(path))) {
        throw std::invalid_argument("Optimizer input must be a regular file");
    }
    const auto size = fs::file_size(path);
    if (size < header_bytes || size > limit) {
        throw std::invalid_argument("Optimizer input is outside the registered byte length");
    }
    Bytes data(size);
    std::ifstream input(path, std::ios::binary);
    input.exceptions(std::ios::failbit | std::ios::badbit);
    input.read(reinterpret_cast<char*>(data.data()), static_cast<std::streamsize>(size));
    if (input.peek() != std::char_traits<char>::eof()) {
        throw std::invalid_argument("Optimizer input changed length during intake");
    }
    return data;
}

void write_bytes(std::ofstream& output, const Bytes& data) {
    output.write(reinterpret_cast<const char*>(data.data()), static_cast<std::streamsize>(data.size()));
}

void write_file(const fs::path& path, const Bytes& data) {
    if (fs::exists(path)) throw std::invalid_argument("Optimizer output is already present");
    std::ofstream output;
    output.exceptions(std::ios::failbit | std::ios::badbit);
    output.open(path, std::ios::binary);
    write_bytes(output, data);
    output.close();
}

unsigned read_header(const Bytes& data, std::string_view type) {
    if (!std::equal(type.begin(), type.end(), data.begin()) ||
        read_word(data, 8, 2) != dims[0] || read_word(data, 10, 2) != dims[1] ||
        read_word(data, 12, 2) != dims[2] || read_word(data, 14, 2) != 2) {
        throw std::invalid_argument("Wrong optimizer magic, axis order, dimensions or GF(2) field");
    }
    return static_cast<unsigned>(read_word(data, 16, 4));
}

bool valid(const Term& term) {
    return term[0] != 0 && term[0] < (U64Local{1} << dims[0]) &&
           term[1] != 0 && term[1] < (U64Local{1} << dims[1]) &&
           (term[2] != 0 || term[3] != 0) && term[3] < (U64Local{1} << 31);
}

std::vector<Word> read_tensor(const fs::path& path) {
    const auto data = read_file(path, header_bytes + tensor_rows * 16);
    if (read_header(data, mixed_magic) != tensor_rows || data.size() != header_bytes + tensor_rows * 16) {
        throw std::invalid_argument("Incorrect centered tensor length");
    }
    std::vector<Word> rows;
    rows.reserve(tensor_rows);
    for (std::size_t offset = header_bytes; offset < data.size(); offset += 16) {
        const auto upper = read_word(data, offset + 8, 8);
        if (upper >= (U64Local{1} << 31)) throw std::invalid_argument("Nonzero tensor padding");
        rows.push_back({read_word(data, offset, 8), upper});
    }
    return rows;
}

Terms read_factors(const fs::path& path) {
    const auto data = read_file(path, header_bytes + capacity * 32);
    const auto count = read_header(data, factor_magic);
    if (count > capacity || data.size() != header_bytes + std::size_t(count) * 32) {
        throw std::invalid_argument("Initial factor capacity or byte length differs");
    }
    Terms result;
    result.reserve(count);
    for (std::size_t offset = header_bytes; offset < data.size(); offset += 32) {
        Term row{read_word(data, offset, 8), read_word(data, offset + 8, 8),
                 read_word(data, offset + 16, 8), read_word(data, offset + 24, 8)};
        if (!valid(row) || (!result.empty() && !term_order(result.back(), row))) {
            throw std::invalid_argument("Factors must be nonzero, canonical, unique and correctly padded");
        }
        result.push_back(row);
    }
    return result;
}

Bytes factor_bytes(const Terms& terms) {
    Bytes data(factor_magic.begin(), factor_magic.end());
    data.reserve(header_bytes + terms.size() * 32);
    for (const auto dimension : dims) append(data, dimension, 2);
    append(data, 2, 2);
    append(data, terms.size(), 4);
    for (const auto& row : terms) {
        for (const auto limb : row) append(data, limb, 8);
    }
    return data;
}

std::vector<BitArr> expand(const Terms& terms) {
    std::vector<BitArr> raw;
    raw.reserve(3 * terms.size());
    for (const auto& row : terms) {
        raw.emplace_back(BitArr{{row[0], 0}});
        raw.emplace_back(BitArr{{row[1], 0}});
        raw.emplace_back(BitArr{{row[2], row[3]}});
    }
    return raw;
}

Terms checked_canonical(const cpd::base::Scheme& scheme) {
    const auto& raw = scheme.get_data();
    if (scheme.get_rank() < 0 || static_cast<unsigned>(scheme.get_rank()) > capacity ||
        raw.size() % 3 != 0 || raw.size() > 3 * capacity) {
        throw std::runtime_error("Live optimizer state escaped the registered term cap");
    }
    Terms rows;
    rows.reserve(static_cast<unsigned>(scheme.get_rank()));
    for (std::size_t offset = 0; offset < raw.size(); offset += 3) {
        const auto &low = raw[offset], &high = raw[offset + 1], &out = raw[offset + 2];
        if (low.none() && high.none() && out.none()) continue;
        const Term row{low[0], high[0], out[0], out[1]};
        if (low[1] != 0 || high[1] != 0 || !valid(row)) {
            throw std::runtime_error("Optimizer state has invalid operands or nonzero padding");
        }
        rows.push_back(row);
    }
    if (rows.size() != static_cast<unsigned>(scheme.get_rank())) {
        throw std::runtime_error("Optimizer live-count ledger differs from its stored terms");
    }
    std::sort(rows.begin(), rows.end(), term_order);
    std::size_t kept = 0;
    for (std::size_t start = 0; start < rows.size();) {
        auto end = start + 1;
        while (end < rows.size() && rows[end] == rows[start]) ++end;
        if ((end - start) & 1U) rows[kept++] = rows[start];
        start = end;
    }
    rows.resize(kept);
    return rows;
}

std::vector<Word> reconstructed(const Terms& factors) {
    std::vector<Word> result(tensor_rows);
    for (const auto& row : factors) {
        for (auto low = row[0]; low; low &= low - 1) {
            for (auto high = row[1]; high; high &= high - 1) {
                auto& cell = result[std::countr_zero(low) * dims[1] + std::countr_zero(high)];
                cell[0] ^= row[2];
                cell[1] ^= row[3];
            }
        }
    }
    return result;
}

Digest digest(const Bytes& bytes) {
    Digest result;
    if (SHA256(bytes.data(), bytes.size(), result.data()) != result.data()) {
        throw std::runtime_error("OpenSSL SHA256 returned an invalid buffer");
    }
    return result;
}

std::string digest_hex(const Digest& digest_bytes) {
    std::ostringstream stream;
    for (const auto byte : digest_bytes) stream << std::hex << std::setw(2) << std::setfill('0') << unsigned(byte);
    return stream.str();
}

U8 operation(unsigned epoch) {
    if (epoch % 1000 == 0) return plus_op;
    return epoch % 100 == 0 ? reduce_op : flip_op;
}

U8 step(cpd::base::Scheme& scheme, U8 op) {
    if (op == plus_op && static_cast<unsigned>(scheme.get_rank()) == capacity) {
        // A successful upstream plus appends one live term. Refuse before it mutates either old term.
        return capacity_refused;
    }
    bool changed = op == flip_op ? scheme.flip() : op == reduce_op ? scheme.reduce() : scheme.plus();
    return changed ? accepted : no_change;
}

unsigned checkpoint(unsigned index, unsigned epochs) {
    return (index * epochs + snapshots - 2) / (snapshots - 1);
}

void save_snapshot(const fs::path& root, unsigned epoch, const Bytes& payload, unsigned count, const Digest& hash) {
    std::ostringstream name;
    name << "snapshot-" << std::setw(6) << std::setfill('0') << epoch << ".factor";
    write_file(root / name.str(), payload);
    std::cout << "snapshot " << epoch << ' ' << count << ' ' << digest_hex(hash) << std::endl;
}

void probe_capacity(const fs::path& input) {
    const auto terms = read_factors(input);
    if (terms.size() != capacity) throw std::invalid_argument("Capacity probe needs 4096 canonical inputs");
    cpd::base::Scheme scheme(expand(terms), dims, seed);
    const auto before = scheme.get_data();
    if (step(scheme, plus_op) != capacity_refused || scheme.get_data() != before ||
        static_cast<unsigned>(scheme.get_rank()) != capacity) {
        throw std::runtime_error("Capacity refusal mutated the live scheme");
    }
    std::cout << "capacity_refused 4096 unchanged" << std::endl;
}

void run(unsigned run_seed, unsigned epochs, const fs::path& mixed, const fs::path& initial, const fs::path& root) {
    if (run_seed != seed || epochs < snapshots - 1 || epochs > last_epoch) {
        throw std::invalid_argument("Unregistered serial seed or epoch limit");
    }
    const auto tensor = read_tensor(mixed);
    const auto initializer = read_factors(initial);
    if (reconstructed(initializer) != tensor) {
        throw std::invalid_argument("Initializer failed exact centered tensor proof");
    }
    if (!fs::create_directory(root)) throw std::invalid_argument("Expected a new optimizer output directory");
    cpd::base::Scheme scheme(expand(initializer), dims, run_seed);
    auto best = initializer;
    auto payload = factor_bytes(best);
    auto hash = digest(payload);
    save_snapshot(root, 0, payload, static_cast<unsigned>(best.size()), hash);

    Bytes header(move_magic.begin(), move_magic.end());
    append(header, run_seed, 4);
    append(header, epochs, 4);
    std::ofstream moves;
    moves.exceptions(std::ios::failbit | std::ios::badbit);
    moves.open(root / "moves.bin", std::ios::binary);
    write_bytes(moves, header);
    unsigned next = 1;
    for (unsigned epoch = 1; epoch <= epochs; ++epoch) {
        const auto op = operation(epoch);
        const auto previous_rank = scheme.get_rank();
        const auto state = step(scheme, op);
        const auto rank = static_cast<unsigned>(scheme.get_rank());
        const std::array<U8, 4> trace{op, state, static_cast<U8>(rank), static_cast<U8>(rank >> 8)};
        moves.write(reinterpret_cast<const char*>(trace.data()), trace.size());
        if (state == accepted) {
            const auto candidate = checked_canonical(scheme);
            if (candidate.size() <= best.size()) {
                auto proposed = factor_bytes(candidate);
                const auto checked_hash = digest(proposed);
                if (checked_hash == hash && proposed != payload) throw std::runtime_error("Factor SHA-256 collision");
                if (candidate.size() < best.size() || checked_hash < hash) {
                    if (reconstructed(candidate) != tensor) {
                        throw std::runtime_error("Optimizer incumbent changed the centered tensor");
                    }
                    best = candidate;
                    payload = std::move(proposed);
                    hash = checked_hash;
                }
            }
        } else if (scheme.get_rank() != previous_rank) {
            throw std::runtime_error("A rejected optimizer operation changed live rank");
        }
        if (next < snapshots && epoch == checkpoint(next, epochs)) {
            if (reconstructed(best) != tensor) {
                throw std::runtime_error("Incumbent snapshot failed the original centered tensor proof");
            }
            moves.flush();
            save_snapshot(root, epoch, payload, static_cast<unsigned>(best.size()), hash);
            ++next;
        }
    }
    moves.close();
    if (next != snapshots) throw std::runtime_error("Incomplete registered snapshot schedule");
    std::cout << "complete " << run_seed << ' ' << epochs << ' ' << snapshots << std::endl;
}
}  // namespace

int main(int argc, char** argv) {
    try {
        if (argc == 2 && std::string_view(argv[1]) == "--identity") {
            std::cout << identity << '\n';
        } else if (argc == 3 && std::string_view(argv[1]) == "--probe-capacity") {
            probe_capacity(argv[2]);
        } else if (argc == 7 && std::string_view(argv[1]) == "run") {
            run(decimal(argv[2]), decimal(argv[3]), argv[4], argv[5], argv[6]);
        } else {
            throw std::invalid_argument("Usage: angle-base-v2 run SEED EPOCHS MIXED INITIAL OUTPUT_DIR");
        }
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 2;
    }
}
