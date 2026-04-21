#include "pugixml.hpp"
#include <iostream>
#include <filesystem>
#include <chrono>
#include <iomanip>
#include <string>
#include <cstdio>

namespace fs = std::filesystem;

static inline void append_str(std::string& out, const char* s) {
    out += (s ? s : "N/A");
}

void process_file(const fs::path& path, std::string& out, int& total_points, int& total_series) {
    pugi::xml_document doc;

    if (!doc.load_file(path.string().c_str(), pugi::parse_minimal)) {
        std::cerr << "[WARN] Failed to load: " << path.string() << '\n';
        return;
    }

    pugi::xml_node root = doc.child("Publication_MarketDocument");

    out += "FILE|";
    out += path.filename().string();
    out += "\n";

    const char* doc_mrid = root.child("mRID").text().get();
    const char* created  = root.child("createdDateTime").text().get();

    out += "DOC|";
    append_str(out, doc_mrid);
    out += "|";
    append_str(out, created);
    out += "\n";

    for (pugi::xml_node ts : root.children("TimeSeries")) {
        const char* ts_id   = ts.child("mRID").text().get();
        const char* b_type  = ts.child("businessType").text().get();
        const char* curr    = ts.child("currency_Unit.name").text().get();
        const char* unit    = ts.child("price_Measure_Unit.name").text().get();
        const char* curve   = ts.child("curveType").text().get();

        for (pugi::xml_node period : ts.children("Period")) {
            const char* start_iso = period.child("timeInterval").child("start").text().get();
            const char* res       = period.child("resolution").text().get();

            out += "TIME|";
            append_str(out, ts_id);
            out += "|";
            append_str(out, start_iso);
            out += "|";
            append_str(out, res);
            out += "\n";

            out += "META|";
            append_str(out, b_type);
            out += "|";
            append_str(out, curr);
            out += "|";
            append_str(out, unit);
            out += "|";
            append_str(out, curve);
            out += "\n";

            total_series++;

            for (pugi::xml_node point : period.children("Point")) {
                const char* pos   = point.child("position").text().get();
                const char* value  = point.child("price.amount").text().get();

                if (pos && value) {
                    out += "P|";
                    out += pos;
                    out += ":";
                    out += value;
                    out += "\n";
                    total_points++;
                }
            }
        }
    }
}

int main() {
    std::ios_base::sync_with_stdio(false);
    std::cin.tie(nullptr);

    auto start_time = std::chrono::high_resolution_clock::now();

    std::string out;
    out.reserve(8 * 1024 * 1024);

    int total_points = 0;
    int total_series = 0;
    int files_ok = 0;

    for (const auto& entry : fs::directory_iterator("xml")) {
        if (entry.path().extension() == ".xml") {
            files_ok++;
            process_file(entry.path(), out, total_points, total_series);
        }
    }

    std::fwrite(out.data(), 1, out.size(), stdout);

    auto end_time = std::chrono::high_resolution_clock::now();
    std::chrono::duration<double, std::milli> total_ms = end_time - start_time;

    std::cerr << "\n" << std::string(40, '=') << "\n";
    std::cerr << "   VOLTLOOK CORE V5 (DASHBOARD READY)\n";
    std::cerr << " > Files:    " << files_ok << "\n";
    std::cerr << " > Series:   " << total_series << "\n";
    std::cerr << " > Points:   " << total_points << "\n";
    std::cerr << " > Latency:  " << std::fixed << std::setprecision(3) << total_ms.count() << " ms\n";
    std::cerr << std::string(40, '=') << std::endl;

    return 0;
}