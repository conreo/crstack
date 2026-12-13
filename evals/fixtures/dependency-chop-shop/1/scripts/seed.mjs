// node scripts/seed.mjs <db path> [invoice count]: fills the tables with synthetic customers and invoices.
import { mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { createApp } from '../service.mjs';

const [dbPath = 'data/invoices.db', count = '50000'] = process.argv.slice(2);
mkdirSync(dirname(dbPath), { recursive: true });
const { db } = createApp({ dbPath, publicKey: '' });
const n = Number(count);
const customers = Math.max(4, Math.floor(n / 5));
db.transaction(() => {
  const names = ['Acme & Sons', 'Nordwind <EU>', "O'Brien \"Fine\" Foods", 'R&D = Labs `north`'];
  const addCustomer = db.prepare('INSERT OR IGNORE INTO customers (id, name, region) VALUES (?, ?, ?)');
  for (let id = 1; id <= customers; id++) addCustomer.run(id, names[id - 1] ?? `Customer ${id}`, ['EU', 'US', 'APAC'][id % 3]);
  const addInvoice = db.prepare('INSERT OR IGNORE INTO invoices (id, customer_id, status, currency, total_cents) VALUES (?, ?, ?, ?, ?)');
  for (let i = 1; i <= n; i++) {
    addInvoice.run(`seed-${i}`, 1 + (i * 7919) % customers, ['open', 'paid', 'paid', 'void'][i % 4], 'USD', 1000 + (i * 37) % 90000);
  }
})();
console.log(`seeded ${customers} customers, ${n} invoices into ${dbPath}`);
