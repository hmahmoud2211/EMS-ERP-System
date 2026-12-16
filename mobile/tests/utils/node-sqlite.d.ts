/** The part of Node's SQLite that `fakeSqlite.ts` uses; the app's types leave Node's out. */
declare module 'node:sqlite' {
  export class DatabaseSync {
    constructor(path: string);
    exec(sql: string): void;
    prepare(sql: string): {
      run(...values: unknown[]): unknown;
      get(...values: unknown[]): unknown;
      all(...values: unknown[]): Record<string, unknown>[];
    };
    close(): void;
  }
}
