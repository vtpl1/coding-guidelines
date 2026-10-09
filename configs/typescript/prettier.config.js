// Baseline Prettier configuration (TS-TOOL-2, TS-STY-1). prettier 3.9.9. CI: prettier --check .

/** @type {import("prettier").Config} */
const config = {
  printWidth: 100, // GEN-8
  tabWidth: 2,
  useTabs: false,
  semi: true,
  singleQuote: false,
  quoteProps: "as-needed",
  trailingComma: "all",
  bracketSpacing: true,
  arrowParens: "always",
  endOfLine: "lf", // GEN-10
  embeddedLanguageFormatting: "off",
};

export default config;
