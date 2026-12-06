"""Verified local Ganache batch-size experiment; no private keys required."""
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import time
import uuid

BASE_DIR = Path(__file__).resolve().parent.parent
ORIGINAL_JSON_DIR = BASE_DIR / 'orijinal_jsonlar'
RESULT_DIR = BASE_DIR / 'sonuc'
RPC_URL = os.environ.get('GANACHE_RPC_URL', 'http://127.0.0.1:7545')
CONTRACT_ADDRESS = os.environ.get('BENCHMARK_REGISTRY_ADDRESS', '0x118F2B1CDb501E3cF1917A3B901941275d98b70D')
BATCH_SIZES = [10, 50, 100, 500, 2229]
REPEAT_COUNT = 5
EXPECTED_COUNT = 2229
EXPECTED_ROOT = 'd429174472ed5bb99b7849a3a9112849ad55b73f149848dd3044c209c2781db2'
ABI = [
    {'type':'function','name':'owner','inputs':[], 'outputs':[{'type':'address'}], 'stateMutability':'view'},
    {'type':'function','name':'storeMerkleRoot','inputs':[{'name':'batchId','type':'string'},{'name':'merkleRoot','type':'bytes32'}], 'outputs':[], 'stateMutability':'nonpayable'},
    {'type':'function','name':'getMerkleRoot','inputs':[{'name':'batchId','type':'string'}], 'outputs':[{'type':'bytes32'}], 'stateMutability':'view'},
]


def canonical_json_hash(path):
    with path.open('r', encoding='utf-8') as f:
        data = json.load(f)
    canonical = json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(canonical.encode('utf-8')).digest()


def build_merkle_root(hashes):
    if not hashes:
        raise ValueError('Bos batch.')
    level = list(hashes)
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256(level[i] + level[i+1]).digest()
                 for i in range(0, len(level), 2)]
    return level[0]


def write_csv(path, rows):
    if not rows:
        return
    # Replace only this run's checkpoint, never previous runs' files.
    tmp = path.with_suffix('.tmp')
    with tmp.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def main():
    from web3 import Web3
    w = Web3(Web3.HTTPProvider(RPC_URL, request_kwargs={'timeout': 30}))
    if not w.is_connected():
        raise RuntimeError('Ganache baglantisi basarisiz. Ganache uygulamasini acin.')
    if w.eth.chain_id != 1337:
        raise RuntimeError(f'Beklenmeyen chain ID: {w.eth.chain_id}; yalnizca yerel Ganache 1337 kullanilmali.')
    address = Web3.to_checksum_address(CONTRACT_ADDRESS)
    code_size = len(w.eth.get_code(address))
    if not code_size:
        raise RuntimeError('Contract kodu bulunamadi; dogru Ganache workspace ve adresi kontrol edin.')
    contract = w.eth.contract(address=address, abi=ABI)
    owner = Web3.to_checksum_address(contract.functions.owner().call())
    if owner not in [Web3.to_checksum_address(a) for a in w.eth.accounts]:
        raise RuntimeError('Contract sahibi yerel Ganache hesaplari arasinda degil.')
    print('GANACHE BAGLANTISI: BASARILI')
    print('Chain ID:', w.eth.chain_id)
    print('Contract:', address)
    print('Contract kod boyutu:', code_size)
    print('Yetkili hesap:', owner)

    files = sorted(p for p in ORIGINAL_JSON_DIR.iterdir() if p.is_file() and p.suffix.lower() == '.json')
    if len(files) != EXPECTED_COUNT:
        raise RuntimeError(f'Beklenen JSON sayisi: {EXPECTED_COUNT}, bulunan: {len(files)}')
    hashes = [canonical_json_hash(p) for p in files]
    full_root = build_merkle_root(hashes).hex()
    if full_root != EXPECTED_ROOT:
        raise RuntimeError(f'Veri seti root eslesmesi basarisiz: {full_root}')
    print('JSON sayisi:', len(files))
    print('Tam veri seti Merkle Root:', full_root)
    print('Root Match: True')

    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    run_id = uuid.uuid4().hex[:12]
    raw_path = RESULT_DIR / f'verified_batch_size_raw_{run_id}.csv'
    summary_path = RESULT_DIR / f'verified_batch_size_summary_{run_id}.csv'
    audit_path = RESULT_DIR / f'verified_batch_size_transactions_{run_id}.csv'
    raw, audit = [], []
    total = len(hashes)
    expected_transactions = sum(math.ceil(total / b) for b in BATCH_SIZES) * REPEAT_COUNT
    print('Beklenen toplam transaction:', expected_transactions)
    print('Run ID:', run_id)

    for size in BATCH_SIZES:
        count = math.ceil(total / size)
        for repeat in range(1, REPEAT_COUNT + 1):
            print(f'\nBATCH SIZE: {size} | TEKRAR: {repeat}/{REPEAT_COUNT}', flush=True)
            t0 = time.perf_counter()
            roots = [build_merkle_root(hashes[i:i+size]) for i in range(0, total, size)]
            merkle_time = time.perf_counter() - t0
            if len(roots) != count or any(root == bytes(32) for root in roots):
                raise RuntimeError('Batch root kontrolu basarisiz.')
            ids = [f'{run_id}_BS{size:04d}_R{repeat:02d}_B{i:04d}' for i in range(1, count+1)]
            for batch_id in ids:
                if bytes(contract.functions.getMerkleRoot(batch_id).call()) != bytes(32):
                    raise RuntimeError(f'Batch ID zaten mevcut: {batch_id}')

            # The timing window includes sequential transaction calls and receipts,
            # not hashing, prechecks, or readback. Same method as verified benchmark.
            receipts = []
            gas = 0
            t0 = time.perf_counter()
            for batch_id, root in zip(ids, roots):
                tx = contract.functions.storeMerkleRoot(batch_id, root).transact({'from': owner})
                receipt = w.eth.wait_for_transaction_receipt(tx, timeout=120)
                if receipt.status != 1:
                    raise RuntimeError(f'Transaction basarisiz: {w.to_hex(tx)}')
                gas += receipt.gasUsed
                receipts.append(receipt)
            blockchain_time = time.perf_counter() - t0

            # Independent on-chain storage readback, outside measured interval.
            for index, (batch_id, root, receipt) in enumerate(zip(ids, roots, receipts), start=1):
                stored = bytes(contract.functions.getMerkleRoot(batch_id).call())
                if stored != root:
                    raise RuntimeError(f'Root geri okuma hatasi: {batch_id}')
                audit.append({
                    'Run ID': run_id, 'Batch Size': size, 'Repeat': repeat,
                    'Batch Index': index, 'Batch ID': batch_id,
                    'Records in Batch': min(size, total-(index-1)*size),
                    'Merkle Root': root.hex(), 'Stored Root': stored.hex(),
                    'Transaction Hash': w.to_hex(receipt.transactionHash),
                    'Block Number': receipt.blockNumber, 'Gas Used': receipt.gasUsed,
                    'Status': receipt.status, 'Readback Verified': True,
                    'Contract Address': address, 'Chain ID': w.eth.chain_id,
                })
            pipeline = merkle_time + blockchain_time
            raw.append({
                'Total JSON Count': total, 'Batch Size': size, 'Repeat': repeat,
                'Batch Count': count, 'Transaction Count': count, 'Total Gas Used': gas,
                'Gas per Transaction': gas/count,
                'Merkle Build Total Time (s)': merkle_time,
                'Blockchain Registration Total Time (s)': blockchain_time,
                'Total Pipeline Time (s)': pipeline, 'Verified': True,
            })
            write_csv(raw_path, raw)
            write_csv(audit_path, audit)
            print('Transaction:', count)
            print('Toplam gas:', gas)
            print('Transaction basina gas:', gas/count)
            print('Merkle Build (s):', round(merkle_time, 6))
            print('Blockchain Time (s):', round(blockchain_time, 6))
            print('Pipeline Time (s):', round(pipeline, 6))
            print(f'Dogrulanan root: {count}/{count}', flush=True)

    if len(audit) != expected_transactions or len(raw) != len(BATCH_SIZES)*REPEAT_COUNT:
        raise RuntimeError('Deney sayilari beklenen degerlerle eslesmiyor.')
    if len({r['Transaction Hash'] for r in audit}) != expected_transactions:
        raise RuntimeError('Tekrarlanan transaction hash bulundu.')
    summary = []
    for size in BATCH_SIZES:
        subset = [r for r in raw if r['Batch Size'] == size]
        result = {'Total JSON Count': total, 'Batch Size': size, 'Repeat Count': len(subset)}
        metrics = [
            ('Transaction', 'Transaction Count', ''), ('Gas', 'Total Gas Used', ''),
            ('Gas per Transaction', 'Gas per Transaction', ''),
            ('Merkle Build', 'Merkle Build Total Time (s)', ' (s)'),
            ('Blockchain Time', 'Blockchain Registration Total Time (s)', ' (s)'),
            ('Pipeline Time', 'Total Pipeline Time (s)', ' (s)'),
        ]
        for label, key, unit in metrics:
            values = [r[key] for r in subset]
            result[f'{label} Mean{unit}'] = statistics.mean(values)
            result[f'{label} Std{unit}'] = statistics.stdev(values)
        result['Verified'] = all(r['Verified'] for r in subset)
        summary.append(result)
    write_csv(summary_path, summary)
    print('\nVERIFIED BATCH SIZE BENCHMARK TAMAMLANDI')
    for row in summary:
        print(f"\nBatch Size: {row['Batch Size']}")
        print('Transaction:', row['Transaction Mean'])
        print('Gas:', row['Gas Mean'], '+/-', row['Gas Std'])
        for label in ('Merkle Build','Blockchain Time','Pipeline Time'):
            print(f"{label} (s): {row[label+' Mean (s)']:.6f} +/- {row[label+' Std (s)']:.6f}")
        print('Verified:', row['Verified'])
    print('\nRAW CSV:', raw_path)
    print('SUMMARY CSV:', summary_path)
    print('TRANSACTION AUDIT CSV:', audit_path)
    print(f'TUM KAYITLAR DOGRULANDI: {len(audit)}/{expected_transactions}')


if __name__ == '__main__':
    main()
