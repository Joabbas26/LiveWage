//
//  LiveWageTaxEngineTests.swift
//  LiveWageTests
//
//  Created by Codex on 5/5/26.
//

import XCTest
@testable import LiveWage

final class LiveWageTaxEngineTests: XCTestCase {
    func testEstimateMatchesSimpleTexasBaseline() {
        let configuration = EarningsConfiguration(
            salaryAmount: 100_000,
            payFrequency: .annual,
            filingStatus: .single,
            location: .texas,
            workHoursPerDay: 8,
            workDaysPerWeek: 5,
            workStartMinutes: 9 * 60,
            annualBonusAmount: 0,
            monthlyPretaxBenefitsAmount: 0,
            retirementContributionPercent: 0,
            savingsGoalAmount: 5_000
        )

        let estimate = taxEstimate(for: configuration, year: 2026)

        XCTAssertEqual(estimate.taxYear, 2026)
        XCTAssertEqual(estimate.taxableFederalIncome, 83_900, accuracy: 0.01)
        XCTAssertEqual(estimate.federalIncomeTax, 13_170, accuracy: 0.01)
        XCTAssertEqual(estimate.socialSecurityTax, 6_200, accuracy: 0.01)
        XCTAssertEqual(estimate.medicareTax, 1_450, accuracy: 0.01)
        XCTAssertEqual(estimate.stateIncomeTax, 0, accuracy: 0.01)
        XCTAssertEqual(estimate.localIncomeTax, 0, accuracy: 0.01)
        XCTAssertEqual(estimate.annualNet, 79_180, accuracy: 0.01)
        XCTAssertEqual(estimate.netPerSecond, 0.01057425, accuracy: 0.0000001)
    }

    func testNewYorkCityUses2026StateRatesAndCityTax() {
        let estimate = taxEstimate(for: singleFiler(earning: 85_000, in: .newYorkCity), year: 2026)

        // NY: $586 + 5.40% over $13,900 on $77,000 taxable. NYC: $1,813 + 3.876% over $50,000.
        XCTAssertEqual(estimate.stateIncomeTax, 3_993.40, accuracy: 0.01)
        XCTAssertEqual(estimate.localIncomeTax, 2_859.52, accuracy: 0.01)
    }

    func testNewYorkRecaptureTaxesAllIncomeAtFlatRateAboveBlendRange() {
        let estimate = taxEstimate(for: singleFiler(earning: 180_000, in: .newYorkCity), year: 2026)

        // NYAGI is past $157,650 with taxable income under $215,400, so all $172,000 is taxed at 5.90%.
        XCTAssertEqual(estimate.stateIncomeTax, 10_148, accuracy: 0.01)
    }

    func testCaliforniaApplies2026ScheduleAndExemptionCredit() {
        let estimate = taxEstimate(for: singleFiler(earning: 100_000, in: .california), year: 2026)

        // $3,310.88 + 9.3% over $75,197 on $94,100 taxable, less the $158 personal exemption credit.
        XCTAssertEqual(estimate.stateIncomeTax, 4_910.86, accuracy: 0.01)
    }

    func testOhioAddsBaseAmountAboveZeroBracket() {
        let estimate = taxEstimate(for: singleFiler(earning: 60_000, in: LocationOption(rawValue: "ohio")), year: 2026)

        // R.C. 5747.02: $332 + 2.75% of the amount over $26,050.
        XCTAssertEqual(estimate.stateIncomeTax, 822.88, accuracy: 0.01)
    }

    func testEstimateCapsRetirementContributionAtAnnualLimit() {
        var configuration = EarningsConfiguration.default
        configuration.salaryAmount = 500_000
        configuration.location = .texas
        configuration.retirementContributionPercent = 10

        let estimate = LiveWageTaxEngine.estimate(for: configuration)

        XCTAssertEqual(
            estimate.annualRetirementContribution,
            EarningsConfiguration.retirementDeferralLimit,
            accuracy: 0.01
        )
    }

    func testTexasBaselineUses2027FederalTablesAndWageBase() {
        let estimate = taxEstimate(for: singleFiler(earning: 100_000, in: .texas), year: 2027)

        // $5,987 + 22% over $52,025 on $83,400 taxable (Rev. Proc. 2026-35).
        XCTAssertEqual(estimate.taxYear, 2027)
        XCTAssertEqual(estimate.taxableFederalIncome, 83_400, accuracy: 0.01)
        XCTAssertEqual(estimate.federalIncomeTax, 12_889.50, accuracy: 0.01)
        XCTAssertEqual(estimate.annualNet, 79_460.50, accuracy: 0.01)
    }

    func testNewYorkCityUses2027StateRates() {
        let estimate = taxEstimate(for: singleFiler(earning: 85_000, in: .newYorkCity), year: 2027)

        // $572 + 5.30% over $13,900 on $77,000 taxable; NYC rates are unchanged.
        XCTAssertEqual(estimate.stateIncomeTax, 3_916.30, accuracy: 0.01)
        XCTAssertEqual(estimate.localIncomeTax, 2_859.52, accuracy: 0.01)
    }

    func testColoradoUsesGraduatedRatesFrom2027() {
        let colorado = LocationOption.colorado

        // 3.7% to $25,000, then 4.2% to $100,000 (Amendment 87).
        XCTAssertEqual(taxEstimate(for: singleFiler(earning: 100_000, in: colorado), year: 2027).stateIncomeTax, 3_377.80, accuracy: 0.01)

        // Adds 4.4% to $500,000 and 7.4% above it; Social Security caps at the $192,300 wage base.
        let highEarner = taxEstimate(for: singleFiler(earning: 600_000, in: colorado), year: 2027)
        XCTAssertEqual(highEarner.stateIncomeTax, 27_846.60, accuracy: 0.01)
        XCTAssertEqual(highEarner.socialSecurityTax, 11_922.60, accuracy: 0.01)

        // 2026 is still the flat 4.4%.
        XCTAssertEqual(taxEstimate(for: singleFiler(earning: 100_000, in: colorado), year: 2026).stateIncomeTax, 3_691.60, accuracy: 0.01)
    }

    func testAlabamaSubtractsFederalIncomeTax() {
        let estimate = taxEstimate(for: singleFiler(earning: 85_000, in: LocationOption(rawValue: "alabama")), year: 2026)

        // $85,000 less the $4,000 minimum deduction and $9,870 federal tax: $110 + 5% over $3,000.
        XCTAssertEqual(estimate.federalIncomeTax, 9_870, accuracy: 0.01)
        XCTAssertEqual(estimate.stateIncomeTax, 3_516.50, accuracy: 0.01)
    }

    func testConnecticutPhasesOutExemptionAndAddsBackLowBracketBenefit() {
        let estimate = taxEstimate(for: singleFiler(earning: 85_000, in: LocationOption(rawValue: "connecticut")), year: 2026)

        // The $15,000 exemption is gone above $45,000, so $3,925 of bracket tax
        // plus the 2% phase-out add-back of 0.5% over $56,500.
        XCTAssertEqual(estimate.stateIncomeTax, 4_067.50, accuracy: 0.01)
    }

    func testArkansasMovesToUpperTableAboveNinetyFourThousand() {
        let arkansas = LocationOption(rawValue: "arkansas")

        // Standard table: 3.7% less $367.20 on $82,530, less the $29 credit.
        XCTAssertEqual(taxEstimate(for: singleFiler(earning: 85_000, in: arkansas), year: 2026).stateIncomeTax, 2_657.41, accuracy: 0.01)

        // Upper table: 2% on the first $4,700 and 3.7% above it on $147,530, less the $29 credit.
        XCTAssertEqual(taxEstimate(for: singleFiler(earning: 150_000, in: arkansas), year: 2026).stateIncomeTax, 5_349.71, accuracy: 0.01)
    }

    func testOregonCapsFederalSubtractionAndAddsTransitTax() {
        let oregon = LocationOption(rawValue: "oregon")

        // $85,000 less $2,910 and the $8,750 federal tax cap, less the $263 exemption credit.
        let estimate = taxEstimate(for: singleFiler(earning: 85_000, in: oregon), year: 2026)
        XCTAssertEqual(estimate.stateIncomeTax, 5_835.25, accuracy: 0.01)
        XCTAssertEqual(estimate.localIncomeTax, 85, accuracy: 0.01)

        // Above $100,000 the exemption credit is no longer allowed.
        XCTAssertEqual(taxEstimate(for: singleFiler(earning: 120_000, in: oregon), year: 2026).stateIncomeTax, 9_160.75, accuracy: 0.01)
    }

    func testSouthCarolinaPhasesOutIncomeAdjustedDeduction() {
        let estimate = taxEstimate(for: singleFiler(earning: 60_000, in: LocationOption(rawValue: "southCarolina")), year: 2026)

        // SCIAD: $15,000 less 15/55 of the $20,000 over $40,000; then 5.21% less $966.
        XCTAssertEqual(estimate.stateIncomeTax, 1_662.68, accuracy: 0.01)
    }

    func testWisconsinShrinksStandardDeductionWithIncome() {
        let estimate = taxEstimate(for: singleFiler(earning: 60_000, in: LocationOption(rawValue: "wisconsin")), year: 2026)

        // $13,960 less 12% over $20,120, plus the $700 exemption; then $528.85 + 4.4% over $15,110.
        XCTAssertEqual(estimate.stateIncomeTax, 2_069.54, accuracy: 0.01)
    }

    func testMarylandAddsCountyTaxOnStateTaxableIncome() {
        let estimate = taxEstimate(for: singleFiler(earning: 85_000, in: LocationOption(rawValue: "maryland")), year: 2026)

        // $78,450 taxable after the $3,350 deduction and $3,200 exemption; county tax at 3.20%.
        XCTAssertEqual(estimate.stateIncomeTax, 3_673.88, accuracy: 0.01)
        XCTAssertEqual(estimate.localIncomeTax, 2_510.40, accuracy: 0.01)
    }

    func testHawaiiUsesAct24RatesIn2027() {
        let hawaii = LocationOption(rawValue: "hawaii")

        // $75,856 taxable after the $8,000 deduction and $1,144 exemption.
        XCTAssertEqual(taxEstimate(for: singleFiler(earning: 85_000, in: hawaii), year: 2026).stateIncomeTax, 4_656.26, accuracy: 0.01)
        XCTAssertEqual(taxEstimate(for: singleFiler(earning: 85_000, in: hawaii), year: 2027).stateIncomeTax, 4_151.23, accuracy: 0.01)
    }

    func testRhodeIslandAddsHighIncomeSurtaxIn2027() {
        let estimate = taxEstimate(for: singleFiler(earning: 1_200_000, in: LocationOption(rawValue: "rhodeIsland")), year: 2027)

        // No deduction this far above the phase-out; 5.99% to $1M, then 6.99% with the 1% surtax.
        XCTAssertEqual(estimate.stateIncomeTax, 70_645.38, accuracy: 0.01)
    }

    func testNewYorkStateOutsideNYCSkipsCityTax() {
        let estimate = taxEstimate(for: singleFiler(earning: 85_000, in: LocationOption(rawValue: "newYorkState")), year: 2026)

        XCTAssertEqual(estimate.stateIncomeTax, 3_993.40, accuracy: 0.01)
        XCTAssertEqual(estimate.localIncomeTax, 0, accuracy: 0.01)
    }

    private func taxEstimate(for configuration: EarningsConfiguration, year: Int) -> EarningsEstimate {
        LiveWageTaxEngine.estimate(
            for: configuration,
            catalog: LiveWageTaxCatalog(bundle: .main, taxYear: year)
        )
    }

    private func singleFiler(earning salary: Double, in location: LocationOption) -> EarningsConfiguration {
        EarningsConfiguration(
            salaryAmount: salary,
            payFrequency: .annual,
            filingStatus: .single,
            location: location,
            workHoursPerDay: 8,
            workDaysPerWeek: 5,
            workStartMinutes: 9 * 60,
            annualBonusAmount: 0,
            monthlyPretaxBenefitsAmount: 0,
            retirementContributionPercent: 0,
            savingsGoalAmount: 5_000
        )
    }
}
