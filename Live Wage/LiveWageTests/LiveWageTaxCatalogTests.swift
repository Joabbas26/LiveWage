//
//  LiveWageTaxCatalogTests.swift
//  LiveWageTests
//
//  Created by Codex on 5/5/26.
//

import XCTest
@testable import LiveWage

final class LiveWageTaxCatalogTests: XCTestCase {
    func testMissingBundleFallsBackWithoutCrashing() {
        let catalog = LiveWageTaxCatalog(bundle: Bundle(for: Self.self))

        XCTAssertNotNil(catalog.loadingIssue)
        XCTAssertFalse(catalog.availableLocations.isEmpty)

        let profile = catalog.profile(for: .texas)
        XCTAssertEqual(profile.stateRule.strategy, .none)
        XCTAssertNil(profile.localRule)
        XCTAssertEqual(profile.taxLabel, "Federal + FICA estimate")
        XCTAssertTrue(profile.assumptionLabel.contains("federal income tax and FICA only"))
    }

    func testBestYearPicksNewestTableThatIsNotInTheFuture() {
        let years = [2026, 2027]

        XCTAssertEqual(LiveWageTaxTable.bestYear(for: 2026, among: years), 2026)
        XCTAssertEqual(LiveWageTaxTable.bestYear(for: 2027, among: years), 2027)
        XCTAssertEqual(LiveWageTaxTable.bestYear(for: 2030, among: years), 2027)
        XCTAssertEqual(LiveWageTaxTable.bestYear(for: 2025, among: years), 2026)
        XCTAssertNil(LiveWageTaxTable.bestYear(for: 2026, among: []))
    }

    func testAppBundleLoadsTheRequestedTaxYear() {
        XCTAssertTrue(Set(LiveWageTaxTable.bundledYears(in: .main)).isSuperset(of: [2026, 2027]))

        let catalog2026 = LiveWageTaxCatalog(bundle: .main, taxYear: 2026)
        XCTAssertNil(catalog2026.loadingIssue)
        XCTAssertEqual(catalog2026.table.taxYear, 2026)
        XCTAssertEqual(catalog2026.table.retirementDeferralLimit, 24_500)

        let catalog2027 = LiveWageTaxCatalog(bundle: .main, taxYear: 2027)
        XCTAssertNil(catalog2027.loadingIssue)
        XCTAssertEqual(catalog2027.table.taxYear, 2027)
        XCTAssertEqual(catalog2027.table.retirementDeferralLimit, 25_500)
    }

    func testEveryBundledYearCoversTheSameLocations() {
        let expected = Set(LocationOption.bootstrapCases.map(\.rawValue))
        XCTAssertEqual(expected.count, 52)

        for year in LiveWageTaxTable.bundledYears(in: .main) {
            let catalog = LiveWageTaxCatalog(bundle: .main, taxYear: year)
            XCTAssertNil(catalog.loadingIssue, "\(year)")
            XCTAssertEqual(Set(catalog.availableLocations.map(\.rawValue)), expected, "\(year)")
        }
    }

    func testUnknownLocationGetsSafePlaceholderProfile() {
        let catalog = LiveWageTaxCatalog(table: .fallbackBaseline())
        let location = LocationOption(rawValue: "unknownPlace")
        let profile = catalog.profile(for: location)

        XCTAssertEqual(profile.displayName, "Unknown Place")
        XCTAssertEqual(profile.shortName, "UP")
        XCTAssertEqual(profile.stateRule.strategy, .none)
        XCTAssertNil(profile.localRule)
    }
}
