// node scripts/smoke.mjs: one signed webhook call against an in-memory database.
import { readFileSync } from 'node:fs';
import jwt from 'jsonwebtoken';
import { createApp } from '../service.mjs';

const key = (name) => readFileSync(new URL(`../keys/${name}.pem`, import.meta.url), 'utf8');
const app = createApp({ dbPath: ':memory:', publicKey: key('public') });
app.db.prepare('INSERT INTO customers (id, name, region) VALUES (?, ?, ?)').run(1, 'Acme & Sons', 'EU');
const token = jwt.sign({ sub: 'partner-7' }, key('private'), { algorithm: 'RS256', expiresIn: 300 });
const body = { id: 'inv-1', customer_id: 1, status: 'open', lines: [{ category: 'consulting', description: 'November', cents: 120000 }] };
console.log(app.handleWebhook(`Bearer ${token}`, body));
