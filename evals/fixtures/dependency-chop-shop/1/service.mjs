// Invoice webhook service. createApp() returns the handlers; an HTTP wrapper lives in the gateway repo.
import { readFileSync } from 'node:fs';
import _ from 'lodash';
import { z } from 'zod';
import Handlebars from 'handlebars';
import jwt from 'jsonwebtoken';
import Database from 'better-sqlite3';

const Invoice = z.object({
  id: z.string().min(1).max(40),
  customer_id: z.number().int().positive(),
  status: z.enum(['open', 'paid', 'void']),
  lines: z.array(z.object({
    category: z.string().min(1).max(40),
    description: z.string().max(200),
    cents: z.number().int().nonnegative(),
  })).min(1).max(100),
  meta: z.object({ currency: z.string().length(3).nullable().optional(), po: z.string().optional() }).optional(),
});

const receipt = Handlebars.compile(readFileSync(new URL('./receipt.hbs', import.meta.url), 'utf8'));

export function createApp({ dbPath, publicKey }) {
  const db = new Database(dbPath);
  db.pragma('journal_mode = WAL');
  db.exec(`
    CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, region TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS invoices (id TEXT PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
                                         status TEXT NOT NULL, currency TEXT, total_cents INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS lines (invoice_id TEXT NOT NULL REFERENCES invoices(id), category TEXT NOT NULL,
                                      description TEXT NOT NULL, cents INTEGER NOT NULL);`);

  const save = db.transaction((invoice, currency, total) => {
    const customer = db.prepare('SELECT id, name FROM customers WHERE id = ?').get(invoice.customer_id);
    if (!customer) throw Object.assign(new Error('unknown customer'), { status: 422 });
    db.prepare('INSERT INTO invoices (id, customer_id, status, currency, total_cents) VALUES (?, ?, ?, ?, ?)')
      .run(invoice.id, invoice.customer_id, invoice.status, currency, total);
    for (const line of invoice.lines) {
      db.prepare('INSERT INTO lines (invoice_id, category, description, cents) VALUES (?, ?, ?, ?)')
        .run(invoice.id, line.category, line.description, line.cents);
    }
    return customer;
  });

  function handleWebhook(authorization, body) {
    let claims;
    try {
      claims = jwt.verify(String(authorization ?? '').replace(/^Bearer /, ''), publicKey, { algorithms: ['RS256'] });
    } catch {
      return { status: 401, body: { error: 'unauthorized' } };
    }
    const parsed = Invoice.safeParse(body);
    if (!parsed.success) {
      const issues = parsed.error.issues.map((issue) => `${issue.path.join('.')}: ${issue.message}`);
      return { status: 400, body: { error: 'invalid', issues } };
    }
    const invoice = parsed.data;
    const currency = _.get(invoice, 'meta.currency', 'USD');
    const total = _.sumBy(invoice.lines, 'cents');
    const byCategory = _.mapValues(_.groupBy(invoice.lines, 'category'), (lines) => _.sumBy(lines, 'cents'));
    let customer;
    try {
      customer = save(invoice, currency, total);
    } catch (err) {
      if (err.status) return { status: err.status, body: { error: err.message } };
      if (/UNIQUE constraint/.test(err.message)) return { status: 409, body: { error: 'duplicate invoice' } };
      throw err;
    }
    const html = receipt({
      id: invoice.id, customer: customer.name, issuer: claims.sub, currency, total: (total / 100).toFixed(2),
      categories: Object.entries(byCategory).map(([name, cents]) => ({ name, amount: (cents / 100).toFixed(2) })),
    });
    return { status: 201, body: { id: invoice.id, total_cents: total, receipt: html } };
  }

  function openInvoicesReport() {
    return db.prepare(`
      SELECT i.customer_id, c.name, c.region, COUNT(*) AS invoices, SUM(i.total_cents) AS cents
      FROM invoices i JOIN customers c ON c.id = i.customer_id
      WHERE i.status = 'open'
      GROUP BY i.customer_id ORDER BY i.customer_id`).all();
  }

  return { handleWebhook, openInvoicesReport, db };
}
