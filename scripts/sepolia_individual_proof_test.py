import hashlib
import json
import time
from pathlib import Path
from datetime import datetime, timezone
from web3 import Web3

BASE = Path(__file__).resolve().parent.parent
ORIGINAL = BASE / "orijinal_jsonlar"
MODIFIED = BASE / "kontrol_jsonlar"
RESULT = BASE / "sonuc"
TARGET = "00003.json"
RPC = "https://ethereum-sepolia-rpc.publicnode.com"
ADDRESS = "0x52f30AEF1B0e2c05D713A1AA5b39d090E54a6d44"
BATCH = "BATCH_001"
EXPECTED = "d429174472ed5bb99b7849a3a9112849ad55b73f149848dd3044c209c2781db2"


def json_hash(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).digest()


def pair(left, right):
    return hashlib.sha256(left + right).digest()


def build_tree(leaves):
    if not leaves:
        raise ValueError("Bos veri kumesi")
    tree = [list(leaves)]
    while len(tree[-1]) > 1:
        level = tree[-1][:]
        if len(level) % 2:
            level.append(level[-1])
        tree.append([pair(level[i], level[i+1])
                     for i in range(0, len(level), 2)])
    return tree


def make_proof(tree, index):
    proof = []
    for nodes in tree[:-1]:
        sibling = index ^ 1
        h = nodes[sibling] if sibling < len(nodes) else nodes[index]
        proof.append(("left" if index % 2 else "right", h))
        index //= 2
    return proof


def verify(leaf, proof, root):
    for position, sibling in proof:
        if position == "left":
            leaf = pair(sibling, leaf)
        elif position == "right":
            leaf = pair(leaf, sibling)
        else:
            return False
    return leaf == root


def main():
    files = sorted((p for p in ORIGINAL.iterdir()
                    if p.is_file() and p.suffix.lower() == ".json"),
                   key=lambda p: p.name)
    if len(files) != 2229:
        raise RuntimeError(f"Beklenen JSON sayisi 2229, bulunan: {len(files)}")
    index = [p.name for p in files].index(TARGET)
    leaves = [json_hash(p) for p in files]
    tree = build_tree(leaves)
    local_root = tree[-1][0]
    print("JSON sayisi:", len(files))
    print("Yerel Merkle Root:", local_root.hex())
    if local_root.hex() != EXPECTED:
        raise RuntimeError("Yerel root eski BATCH_001 ile eslesmiyor. Test durduruldu.")

    w = Web3(Web3.HTTPProvider(RPC, request_kwargs={"timeout": 30}))
    if not w.is_connected() or w.eth.chain_id != 11155111:
        raise RuntimeError("Sepolia baglantisi dogrulanamadi.")
    address = Web3.to_checksum_address(ADDRESS)
    if not w.eth.get_code(address):
        raise RuntimeError("Kontrat bulunamadi.")
    data = Web3.keccak(text="getMerkleRoot(string)")[:4] + w.codec.encode(["string"], [BATCH])
    block = w.eth.block_number
    t0 = time.perf_counter()
    root = bytes(w.eth.call({"to": address, "data": data}, block_identifier=block))
    read_s = time.perf_counter() - t0
    if len(root) != 32 or root != local_root:
        raise RuntimeError("Sepolia root yerel root ile eslesmiyor.")
    print("Sepolia Merkle Root:", root.hex())
    print("Root Match: True")
    print("Hedef JSON:", TARGET)

    t0 = time.perf_counter_ns()
    proof = make_proof(tree, index)
    gen_us = (time.perf_counter_ns() - t0) / 1000
    t0 = time.perf_counter_ns()
    valid = verify(leaves[index], proof, root)
    verify_us = (time.perf_counter_ns() - t0) / 1000

    modified_hash = json_hash(MODIFIED / TARGET)
    if modified_hash == leaves[index]:
        raise RuntimeError("Degistirilmis JSON ile orijinal JSON hashleri ayni.")
    modified_valid = verify(modified_hash, proof, root)
    bad_proof = list(proof)
    position, sibling = bad_proof[0]
    bad_proof[0] = (position, bytes([sibling[0] ^ 1]) + sibling[1:])
    bad_valid = verify(leaves[index], bad_proof, root)

    print("Proof uzunlugu:", len(proof))
    print("Orijinal JSON:", "ACCEPTED" if valid else "REJECTED")
    print("Degistirilmis JSON:", "ACCEPTED" if modified_valid else "REJECTED")
    print("Gecersiz proof:", "ACCEPTED" if bad_valid else "REJECTED")
    print("Proof olusturma (us):", gen_us)
    print("Proof dogrulama (us):", verify_us)
    print("Sepolia root okuma (s):", read_s)
    passed = valid and not modified_valid and not bad_valid
    result = {
        "network": "Sepolia", "chain_id": 11155111,
        "contract": ADDRESS, "batch_id": BATCH, "block_number": block,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "json_count": len(files), "target_file": TARGET, "leaf_index": index,
        "local_root": local_root.hex(), "sepolia_root": root.hex(),
        "root_match": True, "leaf_hash": leaves[index].hex(),
        "modified_leaf_hash": modified_hash.hex(),
        "proof": [{"position": pos, "hash": h.hex()} for pos, h in proof],
        "proof_length": len(proof), "original_accepted": valid,
        "modified_accepted": modified_valid, "invalid_proof_accepted": bad_valid,
        "proof_generation_us_single": gen_us,
        "proof_verification_us_single": verify_us,
        "sepolia_root_read_s_single": read_s,
        "verification_environment": "off-chain Python against on-chain Sepolia root",
        "transaction_sent": False, "passed": passed
    }
    RESULT.mkdir(parents=True, exist_ok=True)
    out = RESULT / ("sepolia_individual_proof_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f") + ".json")
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("Sonuc dosyasi:", out)
    print("TEST:", "BASARILI (3/3)" if passed else "BASARISIZ")
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
