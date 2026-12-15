/** A base32 secret in groups of four, as authenticator apps accept it typed: "ABCD EFGH …". */
export function groupSecret(secret: string): string {
  return (
    secret
      .replace(/\s+/g, '')
      .match(/.{1,4}/g)
      ?.join(' ') ?? ''
  );
}
