# BankDetails Table Ownership Analysis

## Executive Summary

**Recommendation: Alfred should own the `bankDetails` table.**

Alfred is the banking integration and payment orchestration layer. Bank details are fundamentally banking primitives (IBAN, SWIFT/BIC, account numbers) whose primary lifecycle — creation, validation, and operational use — is most tightly coupled with Alfred's domain of processing banking messages, executing wire transfers, and orchestrating credit/debit flows.

---

## 1. Service Responsibilities Overview

### Backend
- User/merchant-facing API layer
- Serves frontend applications
- Likely handles CRUD for user profiles, KYC, onboarding
- Collects bank details from users during onboarding/settings

### Alfred
- **Banking integration layer / Payment orchestration service**
- Receives credit notifications via **MT910** (SWIFT confirmation of credit) and **CAMT054** (ISO 20022 bank-to-customer debit/credit notification)
- Processes these notifications and distributes to downstream services
- Creates withdrawals via **cash wallet**
- Wire transfer processing hub

### Caishen
- **Direct debit / Collections service**
- Processes eGiro connectivity (electronic direct debit mandate system)
- Creates collection requests
- Manages mandates and recurring payment instructions

### FMS (Financial Management System)
- **Fund management / Treasury service**
- Creates withdrawals (likely settlement or treasury-level payouts)
- Manages fund flows, ledger positions, settlement cycles

---

## 2. What the `bankDetails` Table Contains

A typical `bankDetails` record stores:

| Field | Description | Primary Consumer |
|-------|-------------|-----------------|
| `accountHolderName` | Legal name on the account | Alfred (payment instructions), Caishen (mandates) |
| `iban` | International Bank Account Number | Alfred (MT/CAMT matching), Caishen (eGiro mandates) |
| `swiftBic` | SWIFT/BIC code | Alfred (wire transfers, SWIFT messaging) |
| `bankName` | Name of the bank | Display (Backend) |
| `accountNumber` | Local account number | Alfred, FMS |
| `routingNumber` / `sortCode` | Bank routing identifiers | Alfred (domestic transfers) |
| `currency` | Account currency | Alfred, FMS |
| `accountType` | Savings/Current/etc. | All services |
| `entityId` / `merchantId` | Owner reference | All services |
| `status` | Active/Verified/Suspended | Alfred (validation), Backend (display) |
| `verificationStatus` | KYC/AML verification state | Alfred, Backend |

---

## 3. How Each Service Uses BankDetails

### 3.1 Alfred — Heavy Read + Write (OWNER candidate)

#### Credit Notification Processing (MT910 / CAMT054)
- **MT910** (SWIFT): When a correspondent bank confirms a credit, Alfred receives the message. The message contains the beneficiary account details (IBAN/account number). Alfred must **match incoming credits to the correct merchant/entity** by looking up bank details.
- **CAMT054** (ISO 20022): Bank-to-customer notification containing structured account information. Alfred parses the debtor/creditor account info and **reconciles against stored bank details**.
- This is a **high-frequency, latency-sensitive read path** — every incoming credit triggers a bank details lookup.

#### Withdrawals via Cash Wallet
- When a withdrawal is initiated through the cash wallet, Alfred must:
  1. **Look up beneficiary bank details** (IBAN, SWIFT/BIC)
  2. **Construct the payment instruction** (MT103 for wire, SEPA credit transfer, etc.)
  3. **Submit to the banking rail**
- Alfred is the service that **operationalizes** bank details into actual payment messages.

#### Wire Transfers
- Wire transfers (both domestic and international) require:
  - Originator bank details (the platform's bank account)
  - Beneficiary bank details (the merchant/user's bank account)
  - Intermediary/correspondent bank details (for cross-border)
- Alfred, as the SWIFT/banking gateway, is the service that **assembles wire transfer instructions** from bank details.
- Likely generates **MT103** (single customer credit transfer) or **pacs.008** (ISO 20022 equivalent).

#### Bank Details Validation
- Alfred likely validates bank details at the banking protocol level:
  - IBAN checksum validation
  - SWIFT/BIC directory lookups
  - Sanctions screening integration
  - Account verification (name matching, micro-deposit verification)

**Alfred's usage pattern: Frequent reads for matching, writes for verification status updates, critical operational dependency.**

### 3.2 Backend — Write (Collector) + Read (Display)

- **Collects** bank details from users/merchants during onboarding
- **Displays** bank details in user-facing dashboards
- Performs **basic input validation** (format checks)
- May trigger bank detail **verification workflows** (delegates to Alfred)
- Handles bank detail **update/delete requests** from users

**Backend's usage pattern: CRUD interface for users, but does not operationally depend on bank details for its core logic.**

### 3.3 Caishen — Read (Consumer)

#### eGiro / Direct Debit Mandates
- To set up an eGiro mandate, Caishen needs the **debtor's bank details** (IBAN, BIC)
- The mandate references bank details but the mandate itself is the entity Caishen owns
- Caishen **reads** bank details to populate mandate creation requests

#### Collection Requests
- Collection requests (direct debits) reference the debtor's bank account
- Caishen constructs **pain.008** (ISO 20022 direct debit initiation) messages using bank details
- These are **read-only lookups** — Caishen never modifies bank details

**Caishen's usage pattern: Read-only consumer. Needs bank details to create mandates and collection requests, but never creates or modifies bank details themselves.**

### 3.4 FMS — Read (Consumer)

#### Withdrawal Creation
- FMS creates withdrawals at the treasury/settlement level
- Needs beneficiary bank details to **instruct the withdrawal**
- Likely passes the withdrawal instruction to Alfred for actual execution
- May need bank details for **settlement reconciliation**

**FMS's usage pattern: Read-only consumer. Reads bank details for withdrawal instructions and reconciliation, delegates execution to Alfred.**

---

## 4. Decision Matrix

| Criteria | Backend | Alfred | Caishen | FMS |
|----------|---------|--------|---------|-----|
| Creates bank details records | Yes (from UI) | Yes (from bank verification) | No | No |
| Modifies bank details | Yes (user updates) | Yes (verification status, enrichment) | No | No |
| Deletes bank details | Yes (user requests) | Possibly (compliance) | No | No |
| Reads for core business logic | No (display only) | **Yes (matching, wire transfers)** | Yes (mandates) | Yes (withdrawals) |
| Validates at domain level | Basic format only | **Deep banking validation** | No | No |
| Operational dependency | Low | **Critical** | Medium | Medium |
| Frequency of access | Low-Medium | **Very High** | Medium | Low-Medium |
| Domain alignment | User/Merchant profile | **Banking / Payments** | Collections | Treasury |

---

## 5. Analysis: Why Alfred Should Own bankDetails

### 5.1 Domain Alignment (DDD Bounded Context)

Bank details are **banking primitives**. They exist in the "Banking" bounded context, not the "User Profile" or "Fund Management" context.

- IBAN, SWIFT/BIC, account numbers are concepts that originate from and are validated against the banking network
- Alfred is the **banking gateway** — the service that speaks the language of banks (SWIFT MT, ISO 20022)
- Bank details are not just "data to store" — they are **operational banking artifacts** that Alfred uses to construct payment messages, match incoming credits, and verify account validity

### 5.2 Operational Criticality

Alfred has the **highest operational dependency** on bank details:

1. **Every incoming MT910/CAMT054** requires a bank details lookup for reconciliation
2. **Every withdrawal** requires bank details to construct the payment instruction
3. **Every wire transfer** requires originator + beneficiary bank details
4. **Latency matters** — Alfred cannot afford cross-service API calls for every credit notification

If bank details lived in Backend, Alfred would need to either:
- Make synchronous API calls to Backend for every MT910/CAMT054 (unacceptable latency)
- Maintain a cached/replicated copy (data consistency issues, dual-write problems)

### 5.3 Data Integrity and Enrichment

Alfred is the service that **enriches** bank details beyond what the user provides:
- Validates IBAN checksums against banking standards
- Looks up SWIFT/BIC in the SWIFT directory
- Performs name-matching verification
- Updates verification status based on actual banking responses
- May perform micro-deposit verification

This enrichment cycle means Alfred both **reads and writes** bank details as part of its core business logic.

### 5.4 Wire Transfer Flow

```
User enters bank details → Backend (collects) → Alfred (validates, stores, enriches)
                                                       ↓
Withdrawal request → Cash Wallet → Alfred (looks up bank details, constructs MT103/pacs.008)
                                                       ↓
                                              Bank/SWIFT Network
                                                       ↓
Credit notification (MT910/CAMT054) → Alfred (matches against bank details)
                                                       ↓
                                              FMS / Backend (notification)
```

Alfred sits at the center of every flow that uses bank details operationally.

---

## 6. Why NOT the Other Services

### Why Not Backend?
- Backend **collects** bank details but doesn't **use** them operationally
- It's a pass-through: user submits → Backend forwards to Alfred for storage and validation
- Owning bank details in Backend creates a hard dependency from Alfred → Backend for every payment operation
- Backend's domain is "user experience", not "banking operations"

### Why Not Caishen?
- Caishen is a **pure consumer** of bank details
- Its domain is "collections and mandates", not "bank account management"
- eGiro mandates **reference** bank details but don't own them
- Caishen should call Alfred's API to fetch bank details when creating mandates

### Why Not FMS?
- FMS is also a **pure consumer**
- Its domain is "fund management and treasury", not "bank account management"
- FMS creates withdrawal **instructions** but delegates execution to Alfred
- FMS should reference bank details by ID, not own the data

---

## 7. Recommended Architecture

```
┌─────────────┐     bankDetails CRUD      ┌──────────────────────┐
│   Backend    │ ──────────────────────── → │       Alfred         │
│  (API/UI)    │     (via Alfred API)       │  (bankDetails OWNER) │
│              │ ← ────────────────────── ← │                      │
│              │   validation results        │  • Stores bankDetails│
└─────────────┘                             │  • Validates (IBAN,  │
                                            │    SWIFT, sanctions) │
┌─────────────┐   GET bankDetails by ID     │  • Enriches          │
│   Caishen   │ ──────────────────────── → │  • Matches MT910/    │
│(Collections)│   (read-only API)           │    CAMT054           │
│              │ ← ────────────────────── ← │  • Constructs wire   │
│              │   bank details data         │    transfer messages │
└─────────────┘                             │  • Processes cash    │
                                            │    wallet withdrawals│
┌─────────────┐   GET bankDetails by ID     │                      │
│     FMS     │ ──────────────────────── → │                      │
│ (Treasury)  │   (read-only API)           │                      │
│              │ ← ────────────────────── ← │                      │
└─────────────┘   bank details data         └──────────────────────┘
```

### API Contract from Alfred:

```
# Write operations (Backend → Alfred)
POST   /api/v1/bank-details              # Create (user onboarding)
PUT    /api/v1/bank-details/{id}         # Update
DELETE /api/v1/bank-details/{id}         # Soft delete
POST   /api/v1/bank-details/{id}/verify  # Trigger verification

# Read operations (All services → Alfred)
GET    /api/v1/bank-details/{id}         # Get by ID
GET    /api/v1/bank-details?entityId=X   # Get by entity/merchant
GET    /api/v1/bank-details?iban=X       # Lookup by IBAN (for MT910 matching)

# Events published by Alfred (async):
bankDetails.created
bankDetails.updated
bankDetails.verified
bankDetails.suspended
```

### Event-Driven Alternative for Read-Heavy Consumers:

If Caishen or FMS need low-latency access, Alfred can **publish events** on bank detail changes. Consumers maintain a **read-only projection** (eventual consistency):

```
Alfred (owner) → publishes bankDetails.updated event
                      ↓
              Message Broker (Kafka/RabbitMQ)
                      ↓
        ┌─────────────┼─────────────┐
        ↓             ↓             ↓
    Caishen         FMS         Backend
  (local cache)  (local cache) (local cache)
```

---

## 8. Migration Considerations

If bankDetails currently lives elsewhere, migration to Alfred should:

1. **Phase 1**: Alfred exposes bankDetails API; other services start writing through Alfred
2. **Phase 2**: Data migration from current owner to Alfred's database
3. **Phase 3**: Other services switch reads to Alfred's API (or consume events)
4. **Phase 4**: Decommission old bankDetails table in the previous owner

---

## 9. Summary

| Service | Role with bankDetails |
|---------|----------------------|
| **Alfred** | **OWNER** — stores, validates, enriches, uses operationally for MT910/CAMT054 matching, wire transfers, withdrawals |
| Backend | **Collector/Proxy** — collects from users, forwards to Alfred, displays back |
| Caishen | **Read-only Consumer** — fetches for mandate/collection creation |
| FMS | **Read-only Consumer** — fetches for withdrawal instructions and reconciliation |

**Alfred is the natural owner because bank details are banking primitives, and Alfred is the banking integration service. Every flow that operationally depends on bank details — credit matching, wire transfers, withdrawals — runs through Alfred.**
