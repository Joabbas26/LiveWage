//
//  LiveWageTaxCatalog.swift
//  LiveWage
//
//  Created by Codex on 5/5/26.
//

import Foundation
import OSLog

private let taxCatalogLogger = Logger(
    subsystem: "JoabBastidas.LiveWage",
    category: "TaxCatalog"
)

enum LiveWageTaxCatalogLoadIssue: Equatable {
    case bundledDataUnavailable(String)

    var description: String {
        switch self {
        case .bundledDataUnavailable(let message):
            return message
        }
    }
}

struct LiveWageTaxCatalog {
    static let shared = LiveWageTaxCatalog(bundle: .main)

    let table: LiveWageTaxTable
    let availableLocations: [LocationOption]
    let loadingIssue: LiveWageTaxCatalogLoadIssue?
    private let profilesByID: [String: LocationTaxProfile]

    init(
        table: LiveWageTaxTable,
        loadingIssue: LiveWageTaxCatalogLoadIssue? = nil
    ) {
        self.table = table
        self.loadingIssue = loadingIssue
        self.availableLocations = Self.makeAvailableLocations(from: table)
        self.profilesByID = Dictionary(uniqueKeysWithValues: table.locations.map { ($0.id, $0) })
    }

    // Loads the bundled table for the given year, so a release that bundles next year's rules
    // switches over on January 1 without an app update.
    init(bundle: Bundle, taxYear: Int = Calendar(identifier: .gregorian).component(.year, from: .now)) {
        do {
            let table = try LiveWageTaxTable.loadBundled(bundle: bundle, taxYear: taxYear)
            self.init(table: table)
        } catch {
            taxCatalogLogger.error("Tax catalog fallback engaged: \(error.localizedDescription, privacy: .public)")
            LiveWageTelemetry.shared.taxCatalogFallback(reason: error.localizedDescription)
            self.init(
                table: .fallbackBaseline(),
                loadingIssue: .bundledDataUnavailable(error.localizedDescription)
            )
        }
    }

    func profile(for location: LocationOption) -> LocationTaxProfile {
        if let profile = profilesByID[location.rawValue] {
            return profile
        }

        if let fallback = profilesByID[LocationOption.newYorkCity.rawValue] {
            return fallback
        }

        return .placeholder(
            for: location,
            taxYear: table.taxYear,
            bundledDataUnavailable: loadingIssue != nil
        )
    }

    func profileIfAvailable(for location: LocationOption) -> LocationTaxProfile? {
        profilesByID[location.rawValue]
    }

    private static func makeAvailableLocations(from table: LiveWageTaxTable) -> [LocationOption] {
        guard !table.locations.isEmpty else {
            return LocationOption.bootstrapCases
        }

        return table.locations
            .sorted { $0.displayName.localizedCaseInsensitiveCompare($1.displayName) == .orderedAscending }
            .map { LocationOption(rawValue: $0.id) }
    }
}

struct LiveWageTaxTable: Decodable {
    static let resourcePrefix = "LiveWageTaxData"

    let taxYear: Int
    let federal: FederalTaxTable
    let fica: FICATaxTable
    let retirementDeferralLimit: Double
    let locations: [LocationTaxProfile]

    // Years with a bundled LiveWageTaxData<year>.json, oldest first.
    static func bundledYears(in bundle: Bundle) -> [Int] {
        (bundle.urls(forResourcesWithExtension: "json", subdirectory: nil) ?? [])
            .map { $0.deletingPathExtension().lastPathComponent }
            .filter { $0.hasPrefix(resourcePrefix) }
            .compactMap { Int($0.dropFirst(resourcePrefix.count)) }
            .sorted()
    }

    // The newest table that isn't for a later year; before the first bundled year, the earliest one.
    static func bestYear(for taxYear: Int, among years: [Int]) -> Int? {
        years.last(where: { $0 <= taxYear }) ?? years.first
    }

    static func loadBundled(bundle: Bundle = .main, taxYear: Int) throws -> LiveWageTaxTable {
        guard
            let year = bestYear(for: taxYear, among: bundledYears(in: bundle)),
            let url = bundle.url(forResource: "\(resourcePrefix)\(year)", withExtension: "json")
        else {
            throw LiveWageTaxCatalogDataError.missingBundledFile
        }

        do {
            let data = try Data(contentsOf: url)
            return try JSONDecoder().decode(LiveWageTaxTable.self, from: data)
        } catch {
            throw LiveWageTaxCatalogDataError.decodeFailed(error.localizedDescription)
        }
    }

    static func fallbackBaseline() -> LiveWageTaxTable {
        LiveWageTaxTable(
            taxYear: 2026,
            federal: FederalTaxTable(
                standardDeductions: FilingStatusValues(
                    single: 16_100,
                    marriedJoint: 32_200,
                    headOfHousehold: 24_150
                ),
                brackets: FilingStatusValues(
                    single: [
                        TaxFormula(lowerBound: 0, upperBound: 12_400, baseTax: 0, marginalRate: 0.10),
                        TaxFormula(lowerBound: 12_400, upperBound: 50_400, baseTax: 1_240, marginalRate: 0.12),
                        TaxFormula(lowerBound: 50_400, upperBound: 105_700, baseTax: 5_800, marginalRate: 0.22),
                        TaxFormula(lowerBound: 105_700, upperBound: 201_775, baseTax: 17_966, marginalRate: 0.24),
                        TaxFormula(lowerBound: 201_775, upperBound: 256_225, baseTax: 41_024, marginalRate: 0.32),
                        TaxFormula(lowerBound: 256_225, upperBound: 640_600, baseTax: 58_448, marginalRate: 0.35),
                        TaxFormula(lowerBound: 640_600, upperBound: nil, baseTax: 192_979.25, marginalRate: 0.37)
                    ],
                    marriedJoint: [
                        TaxFormula(lowerBound: 0, upperBound: 24_800, baseTax: 0, marginalRate: 0.10),
                        TaxFormula(lowerBound: 24_800, upperBound: 100_800, baseTax: 2_480, marginalRate: 0.12),
                        TaxFormula(lowerBound: 100_800, upperBound: 211_400, baseTax: 11_600, marginalRate: 0.22),
                        TaxFormula(lowerBound: 211_400, upperBound: 403_550, baseTax: 35_932, marginalRate: 0.24),
                        TaxFormula(lowerBound: 403_550, upperBound: 512_450, baseTax: 82_048, marginalRate: 0.32),
                        TaxFormula(lowerBound: 512_450, upperBound: 768_700, baseTax: 116_896, marginalRate: 0.35),
                        TaxFormula(lowerBound: 768_700, upperBound: nil, baseTax: 206_583.5, marginalRate: 0.37)
                    ],
                    headOfHousehold: [
                        TaxFormula(lowerBound: 0, upperBound: 17_700, baseTax: 0, marginalRate: 0.10),
                        TaxFormula(lowerBound: 17_700, upperBound: 67_450, baseTax: 1_770, marginalRate: 0.12),
                        TaxFormula(lowerBound: 67_450, upperBound: 105_700, baseTax: 7_740, marginalRate: 0.22),
                        TaxFormula(lowerBound: 105_700, upperBound: 201_750, baseTax: 16_155, marginalRate: 0.24),
                        TaxFormula(lowerBound: 201_750, upperBound: 256_200, baseTax: 39_207, marginalRate: 0.32),
                        TaxFormula(lowerBound: 256_200, upperBound: 640_600, baseTax: 56_631, marginalRate: 0.35),
                        TaxFormula(lowerBound: 640_600, upperBound: nil, baseTax: 191_171, marginalRate: 0.37)
                    ]
                )
            ),
            fica: FICATaxTable(
                socialSecurityRate: 0.062,
                socialSecurityWageBase: 184_500,
                medicareRate: 0.0145,
                additionalMedicareRate: 0.009,
                additionalMedicareThresholds: FilingStatusValues(
                    single: 200_000,
                    marriedJoint: 250_000,
                    headOfHousehold: 200_000
                )
            ),
            retirementDeferralLimit: 24_500,
            locations: []
        )
    }
}

enum LiveWageTaxCatalogDataError: LocalizedError {
    case missingBundledFile
    case decodeFailed(String)

    var errorDescription: String? {
        switch self {
        case .missingBundledFile:
            return "No bundled tax data file was found in the app bundle."
        case .decodeFailed(let message):
            return "Unable to decode the bundled tax data: \(message)"
        }
    }
}

struct FederalTaxTable: Decodable {
    let standardDeductions: FilingStatusValues<Double>
    let brackets: FilingStatusValues<[TaxFormula]>
}

struct FICATaxTable: Decodable {
    let socialSecurityRate: Double
    let socialSecurityWageBase: Double
    let medicareRate: Double
    let additionalMedicareRate: Double
    let additionalMedicareThresholds: FilingStatusValues<Double>
}

struct LocationTaxProfile: Decodable {
    let id: String
    let displayName: String
    let shortName: String
    let stateCode: String
    let taxLabel: String
    let assumptionLabel: String
    let stateTaxTitle: String
    let localTaxTitle: String?
    let stateRule: TaxRule
    let localRule: TaxRule?

    static func placeholder(
        for location: LocationOption,
        taxYear: Int,
        bundledDataUnavailable: Bool
    ) -> LocationTaxProfile {
        let assumptionLabel: String

        if bundledDataUnavailable {
            assumptionLabel = "Bundled \(taxYear) location tax data is unavailable right now, so this estimate falls back to federal income tax and FICA only."
        } else {
            assumptionLabel = "This location is not in the bundled \(taxYear) tax catalog yet, so this estimate falls back to federal income tax and FICA only."
        }

        return LocationTaxProfile(
            id: location.rawValue,
            displayName: location.fallbackDisplayName,
            shortName: location.fallbackShortName,
            stateCode: "--",
            taxLabel: "Federal + FICA estimate",
            assumptionLabel: assumptionLabel,
            stateTaxTitle: "State income tax",
            localTaxTitle: nil,
            stateRule: .none,
            localRule: nil
        )
    }
}

struct TaxRule: Decodable {
    let strategy: TaxRuleStrategy
    let taxableBase: TaxableBase
    let flatRate: Double?
    let standardDeductions: FilingStatusValues<Double>?
    let personalCredits: FilingStatusValues<Double>?
    let brackets: FilingStatusValues<[TaxFormula]>?
    let surtaxThreshold: Double?
    let surtaxRate: Double?
    let highIncomeFlatThreshold: Double?
    let highIncomeFlatRate: Double?
    let recapture: FilingStatusValues<RecaptureProfile>?
    let exemption: ExemptionRule?
    // Shrinks standardDeductions as income rises (CT, MD, ME, RI, SC, WI and others).
    let deductionPhaseOut: FilingStatusValues<IncomePhaseOut>?
    // Shrinks personalCredits as income rises (Oregon's exemption credit).
    let creditPhaseOut: FilingStatusValues<IncomePhaseOut>?
    // Lets the state subtract federal income tax from its base (Alabama, Oregon).
    let federalTaxSubtraction: FederalTaxSubtraction?
    // Extra tax that phases in with income on top of the brackets (CT benefit recapture, Arkansas's upper table).
    let addBacks: FilingStatusValues<[TaxAddBack]>?

    static let none = TaxRule(
        strategy: .none,
        taxableBase: .taxableCompensation,
        flatRate: nil,
        standardDeductions: nil,
        personalCredits: nil,
        brackets: nil,
        surtaxThreshold: nil,
        surtaxRate: nil,
        highIncomeFlatThreshold: nil,
        highIncomeFlatRate: nil,
        recapture: nil,
        exemption: nil,
        deductionPhaseOut: nil,
        creditPhaseOut: nil,
        federalTaxSubtraction: nil,
        addBacks: nil
    )
}

enum TaxRuleStrategy: String, Decodable {
    case none
    case flat
    case progressive
    case progressiveWithCredit
    case flatWithExemption
    case flatWithSurtax
    case newYorkRecapture
}

enum TaxableBase: String, Decodable {
    case taxableCompensation
    case federalTaxableIncome
    case pennsylvaniaWages
}

struct TaxFormula: Decodable {
    let lowerBound: Double
    let upperBound: Double?
    let baseTax: Double
    let marginalRate: Double
}

struct ExemptionRule: Decodable {
    let amount: Double
    let singleThreshold: Double
    let marriedJointThreshold: Double
}

// The amount drops by reductionRate for each dollar of income above startIncome, but not below minimum.
struct IncomePhaseOut: Decodable {
    let startIncome: Double
    let reductionRate: Double
    let minimum: Double
}

// Without limits the whole federal income tax is subtracted.
struct FederalTaxSubtraction: Decodable {
    let limits: FilingStatusValues<Double>?
    let limitPhaseOut: FilingStatusValues<IncomePhaseOut>?
}

// Adds rate × (income − startIncome) of tax once income passes startIncome, up to maximum.
struct TaxAddBack: Decodable {
    let startIncome: Double
    let rate: Double
    let maximum: Double
}

struct RecaptureProfile: Decodable {
    let blendStartAGI: Double
    let blendWidth: Double
    let blendUpperTaxableIncome: Double
    let blendFlatRate: Double
    let rampWidth: Double
    let bands: [RecaptureBand]
}

struct RecaptureBand: Decodable {
    let taxableIncomeUpperBound: Double?
    let lowerBound: Double
    let baseAmount: Double
    let incrementalBenefit: Double
}

struct FilingStatusValues<Value: Decodable>: Decodable {
    let single: Value
    let marriedJoint: Value
    let headOfHousehold: Value

    subscript(_ filingStatus: FilingStatus) -> Value {
        switch filingStatus {
        case .single:
            return single
        case .marriedJoint:
            return marriedJoint
        case .headOfHousehold:
            return headOfHousehold
        }
    }
}
