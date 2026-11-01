// Baseline ESLint flat configuration (TS-TOOL-2). eslint 10.12.0, @eslint/js 10.0.1,
// typescript-eslint 8.71.0, typescript 6.0.3, @vitest/eslint-plugin 1.6.27.
// CI: eslint --max-warnings 0 . (TS-STY-1, GEN-9)
// Projects: import baseline from "<path>/eslint.config.js"; export default defineConfig([...baseline, {...}]);
// Project additions: TS-MOD-3 feature-boundary patterns in no-restricted-imports.

import js from "@eslint/js";
import { defineConfig, globalIgnores } from "eslint/config";
import vitest from "@vitest/eslint-plugin";
import tseslint from "typescript-eslint";

const restrictedSyntax = [
  // TS-MOD-1
  { selector: "ExportDefaultDeclaration", message: "TS-MOD-1" },
  { selector: "CallExpression[callee.name='require']", message: "TS-MOD-1" },
  {
    selector: "MemberExpression[object.name='module'][property.name='exports']",
    message: "TS-MOD-1",
  },
  // TS-SAF-1
  { selector: "ImportExpression[source.type!='Literal']", message: "TS-SAF-1" },
  // SEC-7
  { selector: "Literal[value=/-----BEGIN [A-Z ]*PRIVATE KEY-----/]", message: "SEC-7" },
  // TS-PRE-11, DATA-1: a catch clause and a promise rejection handler must take the error
  // (no-unused-vars then requires its use), so a failure cannot become a default value unseen
  { selector: "CatchClause[param=null]", message: "TS-PRE-11" },
  {
    selector: "CallExpression[callee.property.name='catch'] > :function[params.length=0]",
    message: "TS-PRE-11",
  },
  {
    selector:
      "CallExpression[callee.property.name='then'] > :function.arguments:nth-child(2)[params.length=0]",
    message: "TS-PRE-11",
  },
  // TS-PRE-11: `void error` does not use a caught error
  {
    selector: "CatchClause UnaryExpression[operator='void'][argument.type='Identifier']",
    message: "TS-PRE-11",
  },
  {
    selector:
      "CallExpression[callee.property.name=/^(catch|then)$/] > :function UnaryExpression[operator='void'][argument.type='Identifier']",
    message: "TS-PRE-11",
  },
];

// TS-TST-3: the union of Vitest's default `include` and Jest's default `testMatch`
const testFiles = [
  "**/*.{test,spec}.{ts,tsx,mts,cts,js,jsx,mjs,cjs}",
  "**/{test,spec}.{ts,tsx,mts,cts,js,jsx,mjs,cjs}",
  "**/__tests__/**/*.{ts,tsx,mts,cts,js,jsx,mjs,cjs}",
];

const restrictedImports = {
  paths: [
    { name: "axios", message: "TS-MOD-5" },
    { name: "node-fetch", message: "TS-MOD-5" },
  ],
  // TS-PRE-9, OBS-2: the project's telemetry module re-enables these in its own override
  patterns: [
    {
      group: ["@opentelemetry/sdk-*", "@opentelemetry/exporter-*"],
      message: "TS-PRE-9: import telemetry through the project's telemetry module",
    },
  ],
};

// TS-TST-1: test files never wait on wall time
const testRestrictedSyntax = [
  ...restrictedSyntax,
  {
    selector: "NewExpression[callee.name='Promise'] CallExpression[callee.name='setTimeout']",
    message: "TS-TST-1: use fake timers or an injected clock",
  },
  {
    selector: "NewExpression[callee.name='Promise'] CallExpression[callee.name='setInterval']",
    message: "TS-TST-1: use fake timers or an injected clock",
  },
];

export default defineConfig([
  globalIgnores(["dist/**", "coverage/**", "**/gen/**", "**/*.min.js"]),

  js.configs.recommended,
  tseslint.configs.strictTypeChecked, // TS-PRE-3, TS-PRE-5, TS-PRE-7
  tseslint.configs.stylisticTypeChecked,

  {
    linterOptions: {
      noInlineConfig: true, // GEN-7
      reportUnusedDisableDirectives: "error", // GEN-7
    },
    languageOptions: {
      parserOptions: {
        projectService: true,
        tsconfigRootDir: process.cwd(),
      },
    },
    rules: {
      // TS-PRE-3
      eqeqeq: ["error", "always"],
      "no-implicit-coercion": "error",
      "no-param-reassign": "error",
      "@typescript-eslint/no-explicit-any": "error",
      "@typescript-eslint/no-non-null-assertion": "error",
      "@typescript-eslint/explicit-module-boundary-types": "error",
      "@typescript-eslint/explicit-function-return-type": ["error", { allowExpressions: true }],
      "@typescript-eslint/strict-boolean-expressions": "error",
      // TS-PRE-4, GEN-3
      "@typescript-eslint/switch-exhaustiveness-check": [
        "error",
        { considerDefaultExhaustiveForUnions: false, requireDefaultForNonUnion: true },
      ],
      // TS-PRE-5, TS-PRE-11: `void` does not discard a promise
      "@typescript-eslint/no-floating-promises": ["error", { ignoreVoid: false }],
      "@typescript-eslint/no-misused-promises": "error",
      // TS-PRE-11, DATA-1: no empty catch, every catch binds its error and uses it
      "no-empty": ["error", { allowEmptyCatch: false }],
      "preserve-caught-error": ["error", { requireCatchParameter: true }],
      "no-unused-vars": "off",
      "@typescript-eslint/no-unused-vars": [
        "error",
        { vars: "all", args: "after-used", caughtErrors: "all", ignoreRestSiblings: false },
      ],
      // TS-TOOL-5, GEN-7: Stryker disable comments are inline suppressions
      "no-warning-comments": ["error", { terms: ["stryker disable"], location: "start" }],
      // TS-PRE-7
      "no-throw-literal": "off",
      "@typescript-eslint/only-throw-error": "error",
      "@typescript-eslint/use-unknown-in-catch-callback-variable": "error",
      // TS-MOD-2
      "@typescript-eslint/consistent-type-imports": "error",
      // TS-STY-4
      "@typescript-eslint/prefer-readonly": "error",
      // TS-STY-2
      "@typescript-eslint/naming-convention": [
        "error",
        { selector: "default", format: ["camelCase"] },
        {
          selector: "variable",
          modifiers: ["const", "global"],
          format: ["camelCase", "UPPER_CASE"],
        },
        { selector: "typeLike", format: ["PascalCase"] },
        { selector: "import", format: null },
        { selector: "objectLiteralProperty", format: null },
      ],

      // GEN-2
      "max-lines-per-function": ["error", { max: 60, skipBlankLines: true, skipComments: true }],
      "max-statements": ["error", 40],
      "max-depth": ["error", 4],
      "max-params": ["error", 5],
      complexity: ["error", 15],
      // GEN-3
      "no-magic-numbers": "off",
      "@typescript-eslint/no-magic-numbers": [
        "error",
        {
          ignore: [-1, 0, 1, 2],
          ignoreEnums: true,
          ignoreReadonlyClassProperties: true,
          ignoreTypeIndexes: true,
        },
      ],

      // TS-STY-3
      "no-console": "error",
      "no-debugger": "error",
      "no-alert": "error",

      // TS-SAF-1
      "no-eval": "error",
      "no-implied-eval": "off",
      "@typescript-eslint/no-implied-eval": "error",
      "no-new-func": "error",
      "no-script-url": "error",
      "no-restricted-syntax": ["error", ...restrictedSyntax],
      // TS-SAF-2, TS-MOD-5
      "no-restricted-globals": [
        "error",
        { name: "localStorage", message: "TS-SAF-2" },
        { name: "sessionStorage", message: "TS-SAF-2" },
        { name: "fetch", message: "TS-MOD-5" },
      ],
      // TS-SAF-1, TS-SAF-2, TS-SAF-3
      "no-restricted-properties": [
        "error",
        { property: "innerHTML", message: "TS-SAF-1" },
        { property: "outerHTML", message: "TS-SAF-1" },
        { object: "document", property: "write", message: "TS-SAF-1" },
        { object: "document", property: "cookie", message: "TS-SAF-2" },
        { object: "window", property: "fetch", message: "TS-MOD-5" },
        { object: "globalThis", property: "fetch", message: "TS-MOD-5" },
        { object: "Math", property: "random", message: "TS-SAF-3, SEC-3" },
      ],
      // TS-MOD-5, TS-PRE-9
      "no-restricted-imports": ["error", restrictedImports],
    },
  },

  {
    files: testFiles,
    plugins: { vitest },
    rules: {
      // TS-TST-3, GEN-14: no skipped, focused, todo or commented-out Vitest or Jest test.
      // node:test files are not matched by these rules; the TS-TST-3 CI scan covers them
      "vitest/no-disabled-tests": "error",
      "vitest/no-focused-tests": "error",
      "vitest/no-commented-out-tests": "error",
      "vitest/warn-todo": "error",
      // TS-TST-4, GEN-15: every test asserts, every expect is complete and unconditional
      "vitest/expect-expect": "error",
      "vitest/valid-expect": "error",
      "vitest/no-standalone-expect": "error",
      "vitest/no-conditional-expect": "error",
      // TS-TST-1
      "no-restricted-syntax": ["error", ...testRestrictedSyntax],
      "no-restricted-imports": [
        "error",
        {
          ...restrictedImports,
          paths: [
            ...restrictedImports.paths,
            { name: "node:timers/promises", message: "TS-TST-1" },
            { name: "timers/promises", message: "TS-TST-1" },
          ],
        },
      ],
      "max-lines-per-function": "off",
      "@typescript-eslint/no-magic-numbers": "off",
      "@typescript-eslint/no-non-null-assertion": "off",
    },
  },

  {
    files: ["**/*.js", "**/*.mjs", "**/*.cjs"],
    extends: [tseslint.configs.disableTypeChecked],
  },

  // TS-MOD-1: tool configuration files require a default export
  {
    files: ["**/*.config.js", "**/*.config.ts", "**/*.config.mjs"],
    // configuration files run under Node; this baseline reads process.cwd()
    languageOptions: { globals: { process: "readonly" } },
    rules: {
      "@typescript-eslint/no-magic-numbers": "off",
      "no-restricted-syntax": [
        "error",
        ...restrictedSyntax.filter((r) => r.selector !== "ExportDefaultDeclaration"),
      ],
    },
  },
]);
