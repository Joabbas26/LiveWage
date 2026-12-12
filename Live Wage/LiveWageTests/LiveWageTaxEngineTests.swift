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

        let estimate = LiveWageTaxEngine.estimate(for: configuration)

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
        let estimate = LiveWageTaxEngine.estimate(for: singleFiler(earning: 85_000, in: .newYorkCity))

        // NY: $586 + 5.40% over $13,900 on $77,000 taxable. NYC: $1,813 + 3.876% over $50,000.
        XCTAssertEqual(estimate.stateIncomeTax, 3_993.40, accuracy: 0.01)
        XCTAssertEqual(estimate.localIncomeTax, 2_859.52, accuracy: 0.01)
    }

    func testNewYorkRecaptureTaxesAllIncomeAtFlatRateAboveBlendRange() {
        let estimate = LiveWageTaxEngine.estimate(for: singleFiler(earning: 180_000, in: .newYorkCity))

        // NYAGI is past $157,650 with taxable income under $215,400, so all $172,000 is taxed at 5.90%.
        XCTAssertEqual(estimate.stateIncomeTax, 10_148, accuracy: 0.01)
    }

    func testCaliforniaApplies2026ScheduleAndExemptionCredit() {
        let estimate = LiveWageTaxEngine.estimate(for: singleFiler(earning: 100_000, in: .california))

        // $3,310.88 + 9.3% over $75,197 on $94,100 taxable, less the $158 personal exemption credit.
        XCTAssertEqual(estimate.stateIncomeTax, 4_910.86, accuracy: 0.01)
    }

    func testOhioAddsBaseAmountAboveZeroBracket() {
        let estimate = LiveWageTaxEngine.estimate(for: singleFiler(earning: 60_000, in: LocationOption(rawValue: "ohio")))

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
