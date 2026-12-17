// Print-only postinstall: a global npm install downloads LitHermes and
// prints the one line that sets it up. It writes nothing, registers no
// plugin, and never fails the install.
try {
  console.log("LitHermes is downloaded. Set it up with:");
  console.log("  npx --yes --package @litfamily/lithermes@latest -- lithermes install --yes");
} catch {
  // Even a broken stdout must not turn a downloaded package into a failed install.
}
process.exit(0);
