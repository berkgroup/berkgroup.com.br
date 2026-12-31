// Cofre do site de finanças: tudo que é sensível fica criptografado no repositório.
// Uso (senha sempre na variável FIN_SENHA, nunca em arquivo):
//   node financas/scripts/cofre.mjs criar <url-da-api>          cria cofre.json (apaga o acesso com a senha antiga)
//   node financas/scripts/cofre.mjs cifrar <entrada> <saida>    ex.: cartao.json -> financas/cartao.enc.json
//   node financas/scripts/cofre.mjs abrir <entrada>             mostra o conteúdo
//   node financas/scripts/cofre.mjs sync                        baixa a planilha e atualiza data.enc.json
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { webcrypto as C } from 'node:crypto';
const DIR = new URL('../', import.meta.url).pathname;
const COFRE = DIR + 'cofre.json', DATA = DIR + 'data.enc.json';
const b64 = b => Buffer.from(b).toString('base64'), un = s => Buffer.from(s, 'base64');
const senha = process.env.FIN_SENHA;
if (!senha) { console.error('Defina FIN_SENHA.'); process.exit(1); }

async function chave(c) {
  const k = await C.subtle.importKey('raw', new TextEncoder().encode(senha), 'PBKDF2', false, ['deriveKey']);
  return C.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt: un(c.salt), iterations: c.iter }, k, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}
async function cifrar(k, txt) {
  const iv = C.getRandomValues(new Uint8Array(12));
  return { iv: b64(iv), ct: b64(await C.subtle.encrypt({ name: 'AES-GCM', iv }, k, new TextEncoder().encode(txt))) };
}
const abrir = async (k, o) => new TextDecoder().decode(await C.subtle.decrypt({ name: 'AES-GCM', iv: un(o.iv) }, k, un(o.ct)));
const ler = f => JSON.parse(readFileSync(f, 'utf8'));

const [cmd, a, b] = process.argv.slice(2);
if (cmd === 'criar') {
  const c = { salt: b64(C.getRandomValues(new Uint8Array(16))), iter: 600000 };
  Object.assign(c, await cifrar(await chave(c), JSON.stringify({ api: a })));
  writeFileSync(COFRE, JSON.stringify(c) + '\n');
} else {
  const c = ler(COFRE), k = await chave(c);
  const { api } = JSON.parse(await abrir(k, c));   // falha aqui = senha errada
  if (cmd === 'cifrar') writeFileSync(b, JSON.stringify(await cifrar(k, JSON.stringify(ler(a)))) + '\n');
  else if (cmd === 'abrir') console.log(await abrir(k, ler(a)));
  else if (cmd === 'sync') {
    const r = await fetch(api); if (!r.ok) throw new Error('planilha respondeu ' + r.status);
    const d = await r.json();
    if (!(d?.patrimonio?.length > 100)) throw new Error('resposta inválida');
    const novo = JSON.stringify(d);
    const semHora = t => JSON.stringify({ ...JSON.parse(t), updatedAt: null });   // só a hora da leitura mudou: não regrava
    if (!existsSync(DATA) || semHora(await abrir(k, ler(DATA))) !== semHora(novo)) writeFileSync(DATA, JSON.stringify(await cifrar(k, novo)) + '\n');
  } else { console.error('Comando desconhecido.'); process.exit(1); }
}
