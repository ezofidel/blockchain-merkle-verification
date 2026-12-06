import os
import json
import csv
import time
import hashlib
import statistics
import uuid
import sys

from web3 import Web3


# ============================================================
# AYARLAR
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

ORIGINAL_JSON_DIR = os.path.join(
    BASE_DIR, "orijinal_jsonlar"
)

RESULT_DIR = os.path.join(BASE_DIR, "sonuc")

os.makedirs(RESULT_DIR, exist_ok=True)

RUN_ID = uuid.uuid4().hex[:12]

RAW_CSV_PATH = os.path.join(
    RESULT_DIR,
    f"verified_benchmark_raw_{RUN_ID}.csv"
)

SUMMARY_CSV_PATH = os.path.join(
    RESULT_DIR,
    f"verified_benchmark_summary_{RUN_ID}.csv"
)

AUDIT_CSV_PATH = os.path.join(
    RESULT_DIR,
    f"verified_benchmark_transactions_{RUN_ID}.csv"
)

RPC_URL = "http://127.0.0.1:7545"

CONTRACT_ADDRESS = (
    "0xb1185ADF056d03D3cad499D09897Cfd9c689e7C3"
)

REPEAT_COUNT = 5

TEST_CONFIGS = [
    ("N100", 100),
    ("N1000", 1000),
    ("N2229", 2229)
]


# ============================================================
# CONTRACT ABI
# ============================================================

ABI = [
    {
        "inputs": [],
        "name": "owner",
        "outputs": [{"type": "address"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "recordId", "type": "string"},
            {"name": "dataHash", "type": "bytes32"}
        ],
        "name": "storeIndividualHash",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "batchId", "type": "string"},
            {"name": "merkleRoot", "type": "bytes32"}
        ],
        "name": "storeMerkleRoot",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "recordId", "type": "string"}
        ],
        "name": "getIndividualHash",
        "outputs": [{"type": "bytes32"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "batchId", "type": "string"}
        ],
        "name": "getMerkleRoot",
        "outputs": [{"type": "bytes32"}],
        "stateMutability": "view",
        "type": "function"
    }
]


# ============================================================
# GANACHE BAGLANTISI
# ============================================================

web3 = Web3(Web3.HTTPProvider(RPC_URL))

if not web3.is_connected():
    raise RuntimeError("Ganache baglantisi basarisiz.")

print("GANACHE BAGLANTISI: BASARILI")
print("Chain ID:", web3.eth.chain_id)

contract_address = Web3.to_checksum_address(
    CONTRACT_ADDRESS
)

contract_code = web3.eth.get_code(contract_address)

print("Contract adresi:", contract_address)
print("Contract kod boyutu:", len(contract_code))

if len(contract_code) == 0:
    raise RuntimeError(
        "Belirtilen adreste smart contract bulunamadi."
    )

contract = web3.eth.contract(
    address=contract_address,
    abi=ABI
)

owner = contract.functions.owner().call()

accounts = web3.eth.accounts

if owner not in accounts:
    raise RuntimeError(
        "Contract sahibi Ganache hesaplari arasinda degil."
    )

sender_account = owner

print("Contract sahibi:", owner)
print("Yetkili hesap kontrolu: BASARILI")


# ============================================================
# JSON HASH
# ============================================================

def canonical_json_hash(file_path):

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    canonical_json = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    )

    return hashlib.sha256(
        canonical_json.encode("utf-8")
    ).hexdigest()


# ============================================================
# MERKLE TREE
# ============================================================

def hash_pair(left_hash, right_hash):

    combined = (
        bytes.fromhex(left_hash)
        + bytes.fromhex(right_hash)
    )

    return hashlib.sha256(combined).hexdigest()


def build_merkle_root(hashes):

    if not hashes:
        raise ValueError("Hash listesi bos.")

    current_level = hashes[:]

    while len(current_level) > 1:

        if len(current_level) % 2 == 1:
            current_level.append(current_level[-1])

        next_level = []

        for i in range(0, len(current_level), 2):

            next_level.append(
                hash_pair(
                    current_level[i],
                    current_level[i + 1]
                )
            )

        current_level = next_level

    return current_level[0]


# ============================================================
# TRANSACTION KONTROLU
# ============================================================

def send_transaction(function):

    tx_hash = function.transact({
        "from": sender_account
    })

    receipt = web3.eth.wait_for_transaction_receipt(
        tx_hash,
        timeout=120
    )

    if receipt.status != 1:
        raise RuntimeError(
            f"Transaction basarisiz: {tx_hash.hex()}"
        )

    return receipt


def verify_individual_hash(record_id, expected_hash):

    stored_hash = (
        contract.functions
        .getIndividualHash(record_id)
        .call()
    )

    if bytes(stored_hash) != bytes.fromhex(expected_hash):

        raise RuntimeError(
            f"Hash kaydi dogrulanamadi: {record_id}"
        )


def verify_merkle_root(batch_id, expected_root):

    stored_root = (
        contract.functions
        .getMerkleRoot(batch_id)
        .call()
    )

    if bytes(stored_root) != bytes.fromhex(expected_root):

        raise RuntimeError(
            f"Merkle Root dogrulanamadi: {batch_id}"
        )


# ============================================================
# ON KONTROL - SMOKE TEST
# ============================================================

print()
print("=" * 60)
print("ON KONTROL BASLIYOR")
print("=" * 60)

test_hash = hashlib.sha256(
    b"Blockchain verification test"
).hexdigest()

test_record_id = f"{RUN_ID}_TEST_RECORD"
test_batch_id = f"{RUN_ID}_TEST_BATCH"

start = time.perf_counter()

receipt = send_transaction(
    contract.functions.storeIndividualHash(
        test_record_id,
        bytes.fromhex(test_hash)
    )
)

end = time.perf_counter()

verify_individual_hash(
    test_record_id,
    test_hash
)

print("Individual Hash Status:", receipt.status)
print("Individual Hash Gas:", receipt.gasUsed)
print("Individual Hash Time:", end - start)
print("Individual Hash Readback: VALID")

start = time.perf_counter()

receipt = send_transaction(
    contract.functions.storeMerkleRoot(
        test_batch_id,
        bytes.fromhex(test_hash)
    )
)

end = time.perf_counter()

verify_merkle_root(
    test_batch_id,
    test_hash
)

print("Merkle Root Status:", receipt.status)
print("Merkle Root Gas:", receipt.gasUsed)
print("Merkle Root Time:", end - start)
print("Merkle Root Readback: VALID")

print()
print("ON KONTROL: BASARILI")

if "--smoke-only" in sys.argv:
    print("Tam benchmark baslatilmadi.")
    sys.exit(0)


# ============================================================
# JSON DOSYALARINI BUL
# ============================================================

json_files = sorted([
    file_name
    for file_name in os.listdir(ORIGINAL_JSON_DIR)
    if file_name.lower().endswith(".json")
])

total_json_count = len(json_files)

print()
print("Toplam JSON sayisi:", total_json_count)

if total_json_count < max(n for _, n in TEST_CONFIGS):

    raise RuntimeError(
        "Benchmark icin yeterli JSON dosyasi yok."
    )

print("JSON hashleri hesaplaniyor...")

all_hashes = []

for file_name in json_files:

    file_path = os.path.join(
        ORIGINAL_JSON_DIR,
        file_name
    )

    all_hashes.append(
        canonical_json_hash(file_path)
    )

print("Hash hesaplama tamamlandi.")


# ============================================================
# SONUC LISTELERI
# ============================================================

raw_results = []
summary_results = []
audit_results = []


def add_audit(method, dataset, repeat, record_id, receipt):

    audit_results.append({
        "Run ID": RUN_ID,
        "Dataset": dataset,
        "Method": method,
        "Repeat": repeat,
        "Record ID": record_id,
        "Transaction Hash": web3.to_hex(
            receipt.transactionHash
        ),
        "Block Number": receipt.blockNumber,
        "Gas Used": receipt.gasUsed,
        "Status": receipt.status,
        "Readback Verified": True,
        "Contract Address": contract_address
    })


# ============================================================
# BENCHMARK
# ============================================================

for config_name, n in TEST_CONFIGS:

    selected_hashes = all_hashes[:n]

    for repeat in range(1, REPEAT_COUNT + 1):

        print()
        print("=" * 60)
        print("TEST:", config_name)
        print("JSON SAYISI:", n)
        print("TEKRAR:", repeat, "/", REPEAT_COUNT)
        print("=" * 60)

        # ----------------------------------------------------
        # INDIVIDUAL HASH REGISTRATION
        # ----------------------------------------------------

        old_total_gas = 0
        old_receipts = []

        record_ids = [
            f"{RUN_ID}_{config_name}_R{repeat}_{i}"
            for i in range(n)
        ]

        # Kayitlarin daha once kullanilmadigini kontrol et
        for record_id in record_ids:

            existing = (
                contract.functions
                .getIndividualHash(record_id)
                .call()
            )

            if bytes(existing) != bytes(32):
                raise RuntimeError("Record ID zaten mevcut.")

        # Blockchain kayit suresi baslangici
        old_start = time.perf_counter()

        for record_id, file_hash in zip(
            record_ids, selected_hashes
        ):

            receipt = send_transaction(
                contract.functions.storeIndividualHash(
                    record_id,
                    bytes.fromhex(file_hash)
                )
            )

            old_total_gas += receipt.gasUsed

            old_receipts.append(receipt)

        # Son receipt alindiktan sonra sureyi durdur
        old_end = time.perf_counter()

        old_registration_time = old_end - old_start

        # Kayitlari zincirden geri oku
        # Bu kontrol olculen kayit suresine dahil degildir.

        for record_id, file_hash, receipt in zip(
            record_ids,
            selected_hashes,
            old_receipts
        ):

            verify_individual_hash(
                record_id,
                file_hash
            )

            add_audit(
                "Individual Hash",
                config_name,
                repeat,
                record_id,
                receipt
            )

        print("INDIVIDUAL HASH REGISTRATION")
        print("Transaction:", n)
        print("Toplam gas:", old_total_gas)
        print("Transaction basina gas:", old_total_gas / n)
        print("Kayit suresi:", old_registration_time)
        print("Dogrulanan kayit:", n, "/", n)

        raw_results.append({
            "Dataset": config_name,
            "JSON Count": n,
            "Method": "Individual Hash",
            "Repeat": repeat,
            "Transaction Count": n,
            "Total Gas Used": old_total_gas,
            "Gas per Transaction": old_total_gas / n,
            "Blockchain Registration Time (s)":
                old_registration_time,
            "Merkle Build Time (s)": 0.0,
            "Verified": True
        })

        # ----------------------------------------------------
        # MERKLE TREE OLUSTURMA
        # ----------------------------------------------------

        merkle_build_start = time.perf_counter()

        merkle_root = build_merkle_root(
            selected_hashes
        )

        merkle_build_end = time.perf_counter()

        merkle_build_time = (
            merkle_build_end - merkle_build_start
        )

        # ----------------------------------------------------
        # MERKLE ROOT REGISTRATION
        # ----------------------------------------------------

        batch_id = (
            f"{RUN_ID}_{config_name}_MERKLE_R{repeat}"
        )

        existing_root = (
            contract.functions
            .getMerkleRoot(batch_id)
            .call()
        )

        if bytes(existing_root) != bytes(32):
            raise RuntimeError("Batch ID zaten mevcut.")

        # Blockchain kayit suresi baslangici
        merkle_tx_start = time.perf_counter()

        receipt = send_transaction(
            contract.functions.storeMerkleRoot(
                batch_id,
                bytes.fromhex(merkle_root)
            )
        )

        # Receipt alindiktan sonra sureyi durdur
        merkle_tx_end = time.perf_counter()

        merkle_registration_time = (
            merkle_tx_end - merkle_tx_start
        )

        merkle_total_gas = receipt.gasUsed

        # Zincirden geri okuma, sure olcumunun disinda
        verify_merkle_root(
            batch_id,
            merkle_root
        )

        add_audit(
            "Merkle Root",
            config_name,
            repeat,
            batch_id,
            receipt
        )

        print()
        print("MERKLE ROOT REGISTRATION")
        print("Transaction: 1")
        print("Toplam gas:", merkle_total_gas)
        print("Kayit suresi:", merkle_registration_time)
        print("Merkle Tree suresi:", merkle_build_time)
        print("Merkle Root Readback: VALID")

        raw_results.append({
            "Dataset": config_name,
            "JSON Count": n,
            "Method": "Merkle Root",
            "Repeat": repeat,
            "Transaction Count": 1,
            "Total Gas Used": merkle_total_gas,
            "Gas per Transaction": merkle_total_gas,
            "Blockchain Registration Time (s)":
                merkle_registration_time,
            "Merkle Build Time (s)": merkle_build_time,
            "Verified": True
        })


# ============================================================
# OZET SONUCLAR
# ============================================================

for config_name, n in TEST_CONFIGS:

    for method in [
        "Individual Hash",
        "Merkle Root"
    ]:

        subset = [
            row for row in raw_results
            if row["Dataset"] == config_name
            and row["Method"] == method
        ]

        gas_values = [
            x["Total Gas Used"] for x in subset
        ]

        time_values = [
            x["Blockchain Registration Time (s)"]
            for x in subset
        ]

        build_values = [
            x["Merkle Build Time (s)"]
            for x in subset
        ]

        tx_count = subset[0]["Transaction Count"]

        summary_results.append({
            "Dataset": config_name,
            "JSON Count": n,
            "Method": method,
            "Repeat Count": len(subset),
            "Transaction Count": tx_count,
            "Gas Mean": statistics.mean(gas_values),
            "Gas Std": statistics.stdev(gas_values),
            "Gas per Transaction Mean":
                statistics.mean(gas_values) / tx_count,
            "Time Mean (s)": statistics.mean(time_values),
            "Time Std (s)": statistics.stdev(time_values),
            "Merkle Build Mean (s)":
                statistics.mean(build_values),
            "Merkle Build Std (s)":
                statistics.stdev(build_values),
            "Verified": all(
                x["Verified"] for x in subset
            )
        })


# ============================================================
# CSV DOSYALARINI KAYDET
# ============================================================

def write_csv(path, rows):

    with open(
        path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as csv_file:

        writer = csv.DictWriter(
            csv_file,
            fieldnames=list(rows[0].keys()),
            delimiter=";"
        )

        writer.writeheader()
        writer.writerows(rows)


write_csv(RAW_CSV_PATH, raw_results)

write_csv(SUMMARY_CSV_PATH, summary_results)

write_csv(AUDIT_CSV_PATH, audit_results)


# ============================================================
# SONUCLAR
# ============================================================

print()
print("=" * 60)
print("VERIFIED BLOCKCHAIN BENCHMARK TAMAMLANDI")
print("=" * 60)

for row in summary_results:

    print()
    print("Dataset:", row["Dataset"])
    print("Method:", row["Method"])
    print("Gas Mean:", row["Gas Mean"])
    print(
        "Gas per Transaction:",
        row["Gas per Transaction Mean"]
    )
    print("Time Mean:", row["Time Mean (s)"])
    print("Verified:", row["Verified"])

print()
print("RAW CSV:", RAW_CSV_PATH)
print("SUMMARY CSV:", SUMMARY_CSV_PATH)
print("TRANSACTION AUDIT CSV:", AUDIT_CSV_PATH)

print("TUM KAYITLAR BASARIYLA DOGRULANDI.")