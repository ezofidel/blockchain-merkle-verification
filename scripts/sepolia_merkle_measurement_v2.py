import json
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit
from web3 import Web3

CONTRACT = Web3.to_checksum_address('0x52f30AEF1B0e2c05D713A1AA5b39d090E54a6d44')
ROOT = 'd429174472ed5bb99b7849a3a9112849ad55b73f149848dd3044c209c2781db2'
BATCH = 'S' + secrets.token_hex(4).upper()
w = Web3()

def encode(signature, types=(), values=()):
    return '0x' + (Web3.keccak(text=signature)[:4] + w.codec.encode(list(types), list(values))).hex()

config = {
    'contract': CONTRACT, 'root': '0x' + ROOT, 'batch': BATCH,
    'ownerData': encode('owner()'),
    'readData': encode('getMerkleRoot(string)', ['string'], [BATCH]),
    'writeData': encode('storeMerkleRoot(string,bytes32)', ['string', 'bytes32'], [BATCH, bytes.fromhex(ROOT)]),
}

HTML = r'''<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Sepolia Merkle Root deney olcumu</title>
<style>body{font:16px system-ui,sans-serif;max-width:850px;margin:40px auto;padding:0 18px;color:#18232e} button{padding:12px 16px;margin:8px 8px 8px 0;cursor:pointer} pre{background:#edf1f5;padding:16px;white-space:pre-wrap;overflow-wrap:anywhere} code{overflow-wrap:anywhere} button:disabled{cursor:default}</style>
<h1>Sepolia Merkle Root kayıt deneyi</h1><p>Yalnızca Sepolia test ağında, yeni batch kimliğiyle bir adet kayıt işlemi. ETH transferi yoktur; yalnızca test ağı gas ücreti ödenir.</p>
<p>Kontrat: <code id="contract"></code><br>Batch ID: <code id="batch"></code><br>Merkle Root: <code id="root"></code></p>
<button id="connect">1. MetaMask bağla ve kontrol et</button><button id="send" disabled>2. Merkle Root kaydet ve ölç</button><button id="save" disabled>Sonucu JSON olarak kaydet</button>
<pre id="out">MetaMask bağlantısı bekleniyor.</pre><p><small>Hash alındıktan sonra ilk receipt görülene kadar geçen süre, ağdaki kesin yayın anından itibaren ölçülen süreyle birebir aynı değildir. Cüzdan onayı dahil toplam süre ayrı raporlanır.</small></p>
<script>
'use strict';
const cfg = __CONFIG__;
const $ = id => document.getElementById(id);
for (const key of ['contract','batch','root']) $(key).textContent = cfg[key];
const log = s => { $('out').textContent += '\n' + s; };
let p, account, result;
const rpc = (method, params=[]) => p.request({method, params});
const isSepolia = async () => { if (Number(await rpc('eth_chainId')) !== 11155111) throw Error('Sepolia (11155111) seçili değil.'); };
const read = data => rpc('eth_call', [{to:cfg.contract,data},'latest']);
const sleep = ms => new Promise(r=>setTimeout(r,ms));
const zero = '0x' + '0'.repeat(64);
async function check() {
  await isSepolia();
  if ((await rpc('eth_getCode',[cfg.contract,'latest'])) === '0x') throw Error('Kontrat bulunamadı.');
  const ownerRaw = await read(cfg.ownerData);
  if (ownerRaw.length !== 66) throw Error('owner() yanıtı geçersiz.');
  const owner = '0x'+ownerRaw.slice(-40);
  if (owner.toLowerCase() !== account.toLowerCase()) throw Error('Seçili hesap kontrat sahibi değil.');
  if ((await read(cfg.readData)).toLowerCase() !== zero) throw Error('Batch zaten kayıtlı; yeni deney için Python sunucusunu yeniden başlat.');
}
$('connect').onclick = async () => {
  $('connect').disabled = true;
  $('out').textContent = '';
  try {
    p = window.ethereum?.providers?.find(x=>x.isMetaMask) || window.ethereum;
    if (!p?.request) throw Error('MetaMask tarayıcı eklentisi bulunamadı.');
    const accounts = await rpc('eth_requestAccounts');
    account = accounts[0];
    if (!account) throw Error('Hesap seçilmedi.');
    await check();
    log('Sepolia bağlantısı: OK'); log('Kontrat sahibi: OK'); log('Yeni batch boş: OK'); log('Hesap: '+account);
    $('send').disabled = false;
  } catch(e) { log('HATA: '+e.message); $('connect').disabled=false; }
};
$('send').onclick = async () => {
  $('send').disabled = true;
  try {
    await check();
    const accounts = await rpc('eth_accounts');
    if (!accounts[0] || accounts[0].toLowerCase()!==account.toLowerCase()) throw Error('Hesap değişmiş.');
    const request = {from:account,to:cfg.contract,data:cfg.writeData,value:'0x0'};
    await rpc('eth_call',[request,'latest']); // simulate before sending
    await isSepolia();
    log('Simülasyon: OK. MetaMask onayı bekleniyor.');
    const startedUtc = new Date().toISOString();
    const t0 = performance.now();
    const hash = await rpc('eth_sendTransaction',[request]);
    const tHash = performance.now();
    result = {network:'Sepolia',chain_id:11155111,contract:cfg.contract,batch_id:cfg.batch,root:cfg.root,transaction_hash:hash,request_started_utc:startedUtc,request_to_hash_s:(tHash-t0)/1000};
    $('save').disabled = false;
    log('Transaction hash: '+hash);
    log('Receipt bekleniyor...');
    let receipt = null;
    while (performance.now()-tHash < 300000) {
      await isSepolia();
      receipt = await rpc('eth_getTransactionReceipt',[hash]);
      if (receipt) break;
      await sleep(500);
    }
    if (!receipt) throw Error('Receipt zaman aşımı. İşlem hashini sakla; tekrar gönderme.');
    const tReceipt = performance.now();
    Object.assign(result,{receipt_seen_utc:new Date().toISOString(),hash_to_receipt_s:(tReceipt-tHash)/1000,request_to_receipt_s:(tReceipt-t0)/1000,gas_used:Number(receipt.gasUsed),status:Number(receipt.status),block_number:Number(receipt.blockNumber)});
    log('Status: '+result.status); log('Gas Used: '+result.gas_used);
    log('Hash -> Receipt (s): '+result.hash_to_receipt_s.toFixed(6));
    log('Cüzdan isteği -> Hash (s): '+result.request_to_hash_s.toFixed(6));
    log('Cüzdan isteği -> Receipt (s): '+result.request_to_receipt_s.toFixed(6));
    const tx = await rpc('eth_getTransactionByHash',[hash]);
    result.actual_to = tx?.to ?? null;
    result.direct_call = !!(tx?.to && tx.to.toLowerCase()===cfg.contract.toLowerCase() && (tx.input||tx.data||'').toLowerCase()===cfg.writeData.toLowerCase());
    result.stored_root = await read(cfg.readData);
    result.readback_verified = result.stored_root.toLowerCase()===cfg.root.toLowerCase();
    log('Doğrudan kontrat çağrısı: '+result.direct_call);
    log('Merkle Root Readback: '+(result.readback_verified?'VALID':'INVALID'));
    log('Block: '+result.block_number);
    log('Etherscan: https://sepolia.etherscan.io/tx/'+hash);
    log(result.status===1 && result.readback_verified?'DENEY TAMAMLANDI':'DENEY DOĞRULANAMADI');
  } catch(e) { log('HATA: '+e.message); log('Bir hash alındıysa işlemi tekrar göndermeden önce onu kontrol et.'); }
};
$('save').onclick = () => { if (!result) return; const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'})); const a=document.createElement('a'); a.href=url; a.download='sepolia_merkle_'+cfg.batch+'.json'; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000); };
</script></html>'''.replace('__CONFIG__', json.dumps(config))

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlsplit(self.path).path not in ('/', '/sepolia', '/sepolia/'):
            self.send_error(404)
            return
        body = HTML.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

if __name__ == '__main__':
    print('Sepolia test batch:', BATCH)
    print('Tarayicida ac: http://127.0.0.1:8766/sepolia')
    print('Islem tamamlaninca Ctrl+C ile kapatabilirsiniz.')
    try:
        HTTPServer(('127.0.0.1', 8766), Handler).serve_forever()
    except KeyboardInterrupt:
        print('\nSunucu kapatildi.')
