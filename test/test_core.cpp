// ==========================================================
// test_core.cpp - host-machine unit tests for pure logic
//
// Build + run:
//   cd test
//   c++ -std=c++17 -Wall -Wextra -Werror test_core.cpp -o test_core && ./test_core
//
// No gtest dependency - keeps the bar to run these low. If
// something is wrong, the program exits non-zero and prints
// the first failure.
// ==========================================================
#include "core.h"
#include <cassert>
#include <cstdio>
#include <string>

static int failures = 0;

#define EXPECT_EQ(actual, expected)                                   \
    do {                                                              \
        auto _a = (actual);                                           \
        auto _e = (expected);                                         \
        if (!(_a == _e)) {                                            \
            std::printf("FAIL %s:%d  %s  got=", __FILE__, __LINE__,   \
                        #actual);                                     \
            std::cout << _a << "  expected=" << _e << "\n";           \
            failures++;                                               \
        }                                                             \
    } while (0)

#include <iostream>

static void test_batteryPercent() {
    using core::batteryPercent;
    // Full
    EXPECT_EQ(batteryPercent(4.2f), 100);
    // Empty
    EXPECT_EQ(batteryPercent(3.0f), 0);
    // Below empty is clamped
    EXPECT_EQ(batteryPercent(2.5f), 0);
    // Above full is clamped
    EXPECT_EQ(batteryPercent(4.5f), 100);
    // Midpoint (3.6 V) -> 50 %
    EXPECT_EQ(batteryPercent(3.6f), 50);
    // Low-warn threshold (3.3 V) -> 25 %
    EXPECT_EQ(batteryPercent(3.3f), 25);
}

static void test_formatTime() {
    using core::formatTime;
    EXPECT_EQ(formatTime(0),       std::string("0:00"));
    EXPECT_EQ(formatTime(1000),    std::string("0:01"));
    EXPECT_EQ(formatTime(59000),   std::string("0:59"));
    EXPECT_EQ(formatTime(60000),   std::string("1:00"));
    EXPECT_EQ(formatTime(125000),  std::string("2:05"));
    EXPECT_EQ(formatTime(600000),  std::string("10:00"));
    EXPECT_EQ(formatTime(3599000), std::string("59:59"));
}

static void test_base64() {
    using core::base64Encode;
    EXPECT_EQ(base64Encode(""),       std::string(""));
    EXPECT_EQ(base64Encode("f"),      std::string("Zg=="));
    EXPECT_EQ(base64Encode("fo"),     std::string("Zm8="));
    EXPECT_EQ(base64Encode("foo"),    std::string("Zm9v"));
    EXPECT_EQ(base64Encode("foob"),   std::string("Zm9vYg=="));
    EXPECT_EQ(base64Encode("fooba"),  std::string("Zm9vYmE="));
    EXPECT_EQ(base64Encode("foobar"), std::string("Zm9vYmFy"));
    // Spotify-style creds
    EXPECT_EQ(base64Encode("client:secret"), std::string("Y2xpZW50OnNlY3JldA=="));
}

static void test_progressFillWidth() {
    using core::progressFillWidth;
    const int BAR_W = 236;
    EXPECT_EQ(progressFillWidth(0, 1000, BAR_W),    0);
    EXPECT_EQ(progressFillWidth(1000, 1000, BAR_W), 236);
    EXPECT_EQ(progressFillWidth(500, 1000, BAR_W),  118);
    // Over duration is clamped
    EXPECT_EQ(progressFillWidth(2000, 1000, BAR_W), 236);
    // Zero duration returns 0 (avoids div-by-zero)
    EXPECT_EQ(progressFillWidth(500, 0, BAR_W),     0);
}

static void test_doubleTap() {
    using core::isDoubleTap;
    EXPECT_EQ(isDoubleTap(100, 200, 300), true);   // 100 ms < 300
    EXPECT_EQ(isDoubleTap(100, 400, 300), true);   // boundary
    EXPECT_EQ(isDoubleTap(100, 500, 300), false);  // 400 ms > 300
}

int main() {
    test_batteryPercent();
    test_formatTime();
    test_base64();
    test_progressFillWidth();
    test_doubleTap();

    if (failures > 0) {
        std::printf("\n%d TEST(S) FAILED\n", failures);
        return 1;
    }
    std::printf("All tests passed.\n");
    return 0;
}
