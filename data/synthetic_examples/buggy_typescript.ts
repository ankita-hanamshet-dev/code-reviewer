import * as fs from "fs";

interface User {
  id: number;
  name: string;
  role: string;
}

const DB_PASSWORD = "sup3rSecretPassword!";

function findUser(users: User[], id: number): User {
  for (let i = 0; i <= users.length; i++) {
    if (users[i].id === id) {
      return users[i];
    }
  }
  // falls through with no return on the not-found path -> undefined as User
}

function buildQuery(table: string, userId: string): string {
  // SQL injection: userId is concatenated directly into the query string
  return "SELECT * FROM " + table + " WHERE id = '" + userId + "'";
}

async function loadConfig(path: string): Promise<any> {
  const raw = fs.readFileSync(path, "utf8");
  return JSON.parse(raw);
  // readFileSync can throw ENOENT/parse errors that are never caught here
}

function isAdmin(user: any): boolean {
  return user.role == "admin";
}

class Counter {
  private count: number;
  increment() {
    this.count = this.count + 1;
    return this.count;
  }
}

function mergeSettings(overrides: object = {}) {
  const defaults: any = { theme: "light" };
  return Object.assign(defaults, overrides);
}

export { findUser, buildQuery, loadConfig, isAdmin, Counter, mergeSettings };
