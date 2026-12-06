# Blockchain-Based Integrity Verification with Merkle Trees

This repository contains the smart contracts, verification scripts, security tests, and experimental results developed for a blockchain-assisted integrity verification system for remote sensing object detection outputs.

## Project Overview

The proposed system aims to protect object detection outputs against unauthorized modification using cryptographic and blockchain-based verification mechanisms.

The main components of the system are:

- SHA-256 hashing of JSON detection outputs
- RSA digital signatures
- Authorized signer verification
- Signer authorization and revocation
- Merkle Tree construction
- Merkle Proof generation and verification
- Blockchain-based Merkle Root registration
- Provenance metadata verification
- Security and manipulation tests
- Blockchain performance experiments
- Merkle scalability experiments
- Batch size optimization experiments
- Ethereum Sepolia Testnet validation

## Dataset Information

The source object detection output file, veri.json, contains:

- 12,210 object detection records
- 2,229 unique image names

The source file was separated into individual JSON files according to image names, resulting in 2,229 JSON files.

Therefore, N = 2229 represents the number of unique images with detection records available in the source JSON file.

This value does not represent the complete official DIOR test split.

The exact origin of this image subset and the original object detection inference coverage have not yet been independently confirmed.

The complete DIOR dataset and the complete collection of detection outputs are intentionally excluded from this repository.

## Repository Structure

```text
blockchain-merkle-verification/
|
|-- contracts/
|   |-- MerkleRegistry.sol
|   |-- SignerRegistry.sol
|   |-- BatchRegistry.sol
|   |-- BenchmarkRegistry.sol
|
|-- scripts/
|   |-- generate_keys.py
|   |-- sign_json.py
|   |-- verify_signature.py
|   |-- merkle_tree.py
|   |-- merkle_proof.py
|   |-- invalid_merkle_proof.py
|   |-- security_test_suite.py
|   |-- create_provenance.py
|   |-- verify_provenance.py
|   |-- provenance_attack_tests.py
|   |-- signer_lifecycle_test.py
|   |-- merkle_scalability_test.py
|   |-- real_blockchain_benchmark.py
|   |-- batch_size_benchmark.py
|   |-- real_blockchain_benchmark_verified.py
|   |-- batch_size_benchmark_verified_v2.py
|   |-- sepolia_merkle_measurement_v2.py
|   |-- sepolia_individual_proof_test.py
|
|-- sample_json/
|   |-- original/
|   |   |-- 00003.json
|   |-- modified/
|       |-- 00003.json
|
|-- results/
|   |-- Verified experimental results
|   |-- Transaction audit records
|   |-- Sepolia measurement records
|   |-- Security test results
|   |-- legacy_unverified/
|
|-- requirements.txt
|-- .gitignore
|-- README.md
```

## Requirements

The project requires Python 3 and the following Python packages:

- web3
- cryptography
- python-dotenv
- pandas

The blockchain experiments were conducted using:

- Ganache
- Remix IDE
- Solidity
- MetaMask
- Ethereum Sepolia Testnet
- Etherscan

## Installation

Clone the repository:

```bash
git clone https://github.com/ezofidel/blockchain-merkle-verification.git
```

Open the project directory:

```bash
cd blockchain-merkle-verification
```

Install the required packages:

```bash
pip install -r requirements.txt
```

## Local Blockchain Configuration

The verified local blockchain experiments use Ganache.

RPC endpoint:

```text
http://127.0.0.1:7545
```

Chain ID:

```text
1337
```

The BenchmarkRegistry.sol smart contract should be compiled and deployed using Remix IDE.

Compiler settings used for the updated benchmark:

- Solidity compiler: 0.8.31
- EVM version: Paris
- Optimization: Disabled

Contract addresses must be updated whenever a new contract is deployed or the local blockchain is reset.

A valid contract address from a previous Ganache session may no longer contain deployed bytecode after a workspace reset.

## Integrity Verification Workflow

The integrity verification workflow consists of the following stages:

1. Read the JSON detection output.
2. Convert the JSON data into a canonical representation.
3. Calculate its SHA-256 hash.
4. Generate an RSA digital signature.
5. Verify the digital signature.
6. Verify signer authorization.
7. Construct the Merkle Tree.
8. Generate a Merkle Proof.
9. Verify the Merkle Proof.
10. Compare the calculated Merkle Root with the root registered on the blockchain.

A record is accepted only when the required verification checks are successful.

## JSON Hashing

JSON files are converted into a canonical representation using sorted keys and compact separators.

SHA-256 is then used to calculate a deterministic hash of the canonical JSON data.

Changes to detection information, including class identifiers, confidence scores, image names, or bounding box coordinates, result in different hash values.

## Digital Signature Verification

RSA digital signatures provide authenticity verification for the detection outputs.

The private key is used for signing, and the corresponding public key is used for signature verification.

Modified JSON files fail signature verification when checked against the original signature.

Private keys are not required to be distributed with the repository.

Test keys should be generated locally.

## Authorized Signer Verification

SignerRegistry.sol manages authorized signer fingerprints.

The supported operations include:

- Signer authorization
- Signer revocation
- Authorized signer verification
- Rejection of unauthorized signers

A mathematically valid signature alone is not sufficient for acceptance when signer authorization is required.

## Merkle Tree Construction

Each canonical JSON hash represents a leaf node in the Merkle Tree.

Parent nodes are generated using SHA-256 over the concatenated binary hashes of their child nodes.

If a tree level contains an odd number of nodes, the final node is duplicated.

The resulting Merkle Root represents the collection of detection outputs.

The Merkle Root calculated from the original 2,229 JSON files is:

```text
d429174472ed5bb99b7849a3a9112849ad55b73f149848dd3044c209c2781db2
```

Instead of registering every JSON hash individually, the proposed method registers a single Merkle Root for each batch.

## Merkle Proof Verification

A Merkle Proof contains the sibling hashes and their positions required to reconstruct the Merkle Root from an individual leaf hash.

Proof generation and verification are performed off-chain in Python.

The blockchain provides the registered Merkle Root as an integrity reference.

This architecture reduces blockchain storage and transaction requirements while supporting individual record verification.

## Smart Contracts

### MerkleRegistry.sol

Stores and retrieves Merkle Roots associated with batch identifiers.

This contract was also deployed on the Ethereum Sepolia Testnet.

### SignerRegistry.sol

Manages signer authorization and revocation.

### BatchRegistry.sol

Contains the earlier batch registration implementation.

The updated verified batch-size experiments use BenchmarkRegistry.sol instead.

### BenchmarkRegistry.sol

The updated benchmark contract supports:

- Individual hash registration
- Merkle Root registration
- Individual hash retrieval
- Merkle Root retrieval
- Owner-based access control
- Registration events

The updated performance experiments verify that stored values can be successfully retrieved from the blockchain.

## Security Tests

The main security test suite includes:

1. Original JSON with valid verification information
2. Modified JSON
3. Invalid digital signature
4. Unauthorized signer
5. Invalid Merkle Proof

The expected results are acceptance of the original valid record and rejection of manipulated or unauthorized records.

Additional security experiments include provenance manipulation and signer lifecycle tests.

Results are provided in:

```text
results/security_test_results.csv
results/provenance_attack_results.csv
results/signer_lifecycle_results.csv
```

## Provenance Verification

Provenance metadata provides additional information about the origin and processing history of detection outputs.

The provenance record includes:

- Image ID
- Model name
- Model version
- Timestamp
- Batch ID
- JSON hash

The provenance record is digitally signed.

Manipulation tests evaluate changes to each provenance field.

Modified provenance records are rejected during verification.

Unconfirmed model metadata should not be interpreted as a verified model version.

## Signer Lifecycle Tests

The signer lifecycle experiments evaluate:

- Authorized signer: ACCEPTED
- Never-authorized attacker: REJECTED
- Revoked signer: REJECTED

These tests demonstrate the importance of signer authorization in addition to cryptographic signature validity.

## Updated Verified Blockchain Benchmark

The blockchain performance experiments were repeated using an updated verification procedure.

The following checks were added:

- Deployed smart contract bytecode verification
- Contract owner verification
- Unique registration identifiers
- Transaction receipt status verification
- Blockchain storage readback verification
- Transaction hash recording
- Gas consumption recording

The verified benchmark includes three dataset sizes:

- N = 100
- N = 1000
- N = 2229

Each experiment was repeated five times.

A total of 16,660 benchmark transactions were performed:

- 16,645 individual hash registrations
- 15 Merkle Root registrations

All benchmark records passed the transaction status and storage readback checks.

## Verified Gas Consumption Results

| JSON Count | Individual Transactions | Individual Total Gas | Merkle Transactions | Merkle Total Gas |
|---:|---:|---:|---:|---:|
| 100 | 100 | 4,986,360 | 1 | 49,936 |
| 1000 | 1000 | 49,887,252 | 1 | 49,948 |
| 2229 | 2229 | 111,214,974 | 1 | 49,948 |

The values represent the mean of five repetitions.

For N = 2229, the average gas consumption per individual registration transaction was approximately 49,894.56 gas.

The Merkle-based method reduced total blockchain registration gas consumption by approximately 99.955% for this dataset size.

## Verified Blockchain Registration Time

The blockchain registration time was measured using Python time.perf_counter().

The measurement starts before the transaction submission call and ends after the corresponding transaction receipt is obtained.

For individual registration, the total time includes all sequential transactions and their receipts.

The measurement includes transaction submission, receipt waiting, and associated software overhead.

JSON hashing, Merkle Tree construction, and subsequent blockchain storage readback checks are excluded from the blockchain registration time.

Results are reported as mean plus or minus sample standard deviation.

| JSON Count | Individual Registration (s) | Merkle Registration (s) |
|---:|---:|---:|
| 100 | 4.303975 +/- 0.219903 | 0.043624 +/- 0.003516 |
| 1000 | 43.654271 +/- 2.384307 | 0.044051 +/- 0.002006 |
| 2229 | 95.778213 +/- 13.841196 | 0.038978 +/- 0.005613 |

These measurements were obtained in the local Ganache environment and should not be interpreted as Ethereum mainnet transaction latencies.

## Merkle Scalability Experiments

Merkle Tree construction, proof generation, and proof verification were measured off-chain in Python using time.perf_counter_ns().

For each dataset size:

- Five Merkle Trees were constructed.
- Ten randomly selected proofs were generated and verified per repetition.
- Fifty proof verification measurements were collected.

A total of 150 proof verification tests were performed.

| JSON Count | Tree Build (ms) | Proof Generation (us) | Proof Verification (us) | Proof Length |
|---:|---:|---:|---:|---:|
| 100 | 0.170 | 7.912 | 15.822 | 7 |
| 1000 | 2.030 | 24.204 | 27.390 | 10 |
| 2229 | 4.744 | 47.612 | 30.140 | 12 |

All 150 proof verification tests were successful.

The proof generation and verification times exclude blockchain communication.

Results are available in:

```text
results/merkle_scalability_raw.csv
results/merkle_scalability_summary.csv
```

## Updated Verified Batch Size Experiments

The effect of batch size on blockchain registration performance was evaluated using all 2,229 JSON files.

The tested batch sizes were:

- 10
- 50
- 100
- 500
- 2229

Each configuration was repeated five times.

A total of 1,485 batch registration transactions were performed and successfully verified.

| Batch Size | Transactions | Total Gas | Blockchain Time (s) |
|---:|---:|---:|---:|
| 10 | 223 | 11,140,708 | 6.266858 |
| 50 | 45 | 2,248,140 | 1.344537 |
| 100 | 23 | 1,149,044 | 0.707659 |
| 500 | 5 | 249,800 | 0.162702 |
| 2229 | 1 | 49,960 | 0.037996 |

Increasing the batch size reduces the number of blockchain transactions and total gas consumption.

For these experiments, pipeline time is defined as:

```text
Pipeline Time =
Merkle Tree Construction Time
+ Blockchain Registration Time
```

JSON hashing and subsequent storage verification are excluded from this pipeline measurement.

## Ethereum Sepolia Testnet Validation

The MerkleRegistry contract was deployed on the Ethereum Sepolia Testnet.

Contract address:

```text
0x52f30AEF1B0e2c05D713A1AA5b39d090E54a6d44
```

Chain ID:

```text
11155111
```

Contract explorer:

https://sepolia.etherscan.io/address/0x52f30AEF1B0e2c05D713A1AA5b39d090E54a6d44

The Merkle Root associated with BATCH_001 was retrieved from the Sepolia blockchain and compared with the locally calculated root.

The values matched successfully.

## Sepolia Gas and Registration Time Measurements

Additional Sepolia experiments were conducted to measure actual transaction gas consumption and registration latency.

| Experiment | Gas Used | Hash-to-Receipt Time (s) | Root Readback |
|---|---:|---:|---|
| Initial Sepolia Registration | 139,824 | Not measured | Valid |
| SFE8BA34A | 311,364 | 12.2509 | Valid |
| S841664A3 | 354,358 | 8.6118 | Valid |

The initial transaction was located and verified through Etherscan.

For the two additional experiments, timing was separated into wallet-request-to-hash and hash-to-receipt intervals.

| Batch ID | Wallet Request to Hash (s) | Hash to Receipt (s) | Total Time (s) |
|---|---:|---:|---:|
| SFE8BA34A | 29.1398 | 12.2509 | 41.3907 |
| S841664A3 | 7.4344 | 8.6118 | 16.0462 |

The hash-to-receipt interval does not include the time before the transaction hash was returned by the wallet.

It is not necessarily identical to the exact network broadcast-to-inclusion latency.

The Sepolia transactions were not direct calls to the MerkleRegistry contract. Their gas consumption includes additional wallet execution or delegation overhead.

Therefore, the reported Sepolia gas values represent the entire transactions, not the isolated gas cost of the Merkle Root storage function.

A direct and isolated Sepolia contract call measurement has not been established.

The two timing measurements are individual observations and are not sufficient for a statistically representative network latency estimate.

## Sepolia Transaction References

Initial registration:

https://sepolia.etherscan.io/tx/0x81ed17f150ddcf8ef7be27a80ee1307062fe16a81a933b4b803f284cd3e34b99

Additional registration SFE8BA34A:

https://sepolia.etherscan.io/tx/0x06f74a16833f7bee841afb5ef1030db1e797a1724cefc4a50708354bedfd0355

## Sepolia-Referenced Individual Merkle Proof Verification

An additional experiment was conducted for the individual detection output 00003.json.

The Merkle Tree was constructed from all 2,229 original JSON files.

The locally calculated Merkle Root was compared with BATCH_001 retrieved directly from the Sepolia blockchain.

The roots matched successfully.

Three verification scenarios were tested:

| Test | Result |
|---|---|
| Original JSON and valid proof | ACCEPTED |
| Modified JSON and original proof | REJECTED |
| Original JSON and invalid proof | REJECTED |

Additional measurements:

- Merkle Proof length: 12
- Proof generation time: 15.1 microseconds
- Proof verification time: 39.2 microseconds
- Sepolia Merkle Root retrieval time: approximately 0.232734 seconds
- Successful test outcomes: 3/3

These are single-run measurements.

The proof verification was executed off-chain in Python against the Merkle Root retrieved from Sepolia.

No transaction was sent during the proof verification experiment.

This experiment should not be interpreted as Solidity-based on-chain Merkle Proof execution.

## Running the Updated Verified Benchmark

After deploying BenchmarkRegistry.sol, update the contract address in:

```text
scripts/real_blockchain_benchmark_verified.py
```

Run the preliminary storage verification test:

```bash
python scripts/real_blockchain_benchmark_verified.py --smoke-only
```

Run the complete benchmark:

```bash
python scripts/real_blockchain_benchmark_verified.py
```

The complete experiment requires the original JSON collection.

## Running the Verified Batch Size Benchmark

Update the BenchmarkRegistry contract address in:

```text
scripts/batch_size_benchmark_verified_v2.py
```

Run:

```bash
python scripts/batch_size_benchmark_verified_v2.py
```

The complete batch-size experiment requires all 2,229 original JSON files.

## Running the Merkle Scalability Experiment

```bash
python scripts/merkle_scalability_test.py
```

The original detection output collection is required to reproduce the reported dataset sizes.

## Running the Sepolia Measurement

Run:

```bash
python scripts/sepolia_merkle_measurement_v2.py
```

Open the following local address in a browser with MetaMask installed:

```text
http://127.0.0.1:8766/sepolia
```

Connect the authorized wallet using the Sepolia Testnet.

The script generates a new batch identifier, performs preliminary checks, and measures the transaction and receipt timing.

The original Sepolia contract can only be used for new registrations by its authorized owner.

Other users must deploy their own contract and update the configuration before performing registration experiments.

No private keys are required by the measurement interface.

## Running the Sepolia-Referenced Proof Test

```bash
python scripts/sepolia_individual_proof_test.py
```

This script requires the original JSON collection and the modified 00003.json file in the expected local directories.

The script retrieves the registered Merkle Root from Sepolia and performs the verification tests off-chain.

## Updated Experimental Result Files

The current verified performance results are available in:

```text
results/verified_benchmark_raw_bb4291c0633a.csv
results/verified_benchmark_summary_bb4291c0633a.csv
results/verified_benchmark_transactions_bb4291c0633a.csv

results/verified_batch_size_raw_642868661a25.csv
results/verified_batch_size_summary_642868661a25.csv
results/verified_batch_size_transactions_642868661a25.csv

results/sepolia_merkle_SFE8BA34A.json
results/sepolia_merkle_S841664A3.json
results/sepolia_individual_proof_20261206_115404_137239.json
```

The transaction audit files include transaction identifiers, gas consumption, transaction status, and storage verification results.

New local experiment outputs are saved in the sonuc directory.

## Legacy Results and Experimental Corrections

Earlier benchmark measurements reported approximately 22,200 gas per registration transaction.

However, the earlier implementation did not explicitly verify:

- The presence of deployed contract bytecode
- Successful transaction receipt status
- Successful storage readback

During subsequent inspection, the old benchmark contract address returned an empty bytecode result in the available Ganache environment.

This observation does not conclusively establish the historical state of the blockchain during the original experiments.

Consequently, the earlier benchmark results were treated as unverified and the experiments were repeated using additional validation controls.

The updated verified experiments report approximately 49,900 gas per registration transaction.

Earlier results are preserved in:

```text
results/legacy_unverified/
```

These archived results should not be used as the primary performance results.

The exact reason for the historical 92,014 gas measurement could not be established because the original logHash contract source code was not recovered.

## Reproducibility and Sample Data

A limited number of original and modified JSON samples are included in the repository.

The sample data supports inspection of the JSON structure and basic integrity verification workflows.

For scripts expecting the original local directory structure, the sample files should be copied into:

```text
orijinal_jsonlar/
kontrol_jsonlar/
```

Some scripts require local path and contract address adjustments.

Test RSA keys should be generated locally.

The full-scale experiments require the original collection of 2,229 detection output JSON files, which is intentionally not distributed.

The published sample files alone cannot reproduce the original full-dataset Merkle Root or all reported full-scale performance results.

The published result files allow independent inspection of the recorded measurements.

## Security Notice

Sensitive credentials must not be committed to the repository.

The following information is excluded from the intended distribution:

- RSA private keys
- Attacker private keys
- MetaMask private keys
- Ganache private keys
- Wallet recovery phrases
- Environment files containing credentials
- Complete DIOR dataset
- Complete detection output collection

Users should generate their own test keys and deploy their own local contracts.

## Author

Ezo Fidel Aytekin

Electronics and Communication Engineering

Kocaeli University

Last experimental update: December 6, 2026