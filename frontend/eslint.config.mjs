import { readdirSync } from "node:fs";
import next from "eslint-config-next/core-web-vitals";
import typescript from "eslint-config-next/typescript";

const features = readdirSync(new URL("./src/features", import.meta.url), { withFileTypes: true })
  .filter((entry) => entry.isDirectory())
  .map((entry) => entry.name);

const restrict = (files, patterns) => ({
  files,
  rules: { "no-restricted-imports": ["error", { patterns }] },
});

// Import rules from AGENTS.md.
const boundaries = [
  restrict(
    ["src/app/**/*.{ts,tsx}"],
    [{ regex: "features/[^/]+/.+", message: "Import a feature through its index.ts." }],
  ),
  restrict(
    ["src/lib/**/*.{ts,tsx}", "src/contracts/**/*.{ts,tsx}"],
    [{ regex: "(^@|\\.\\.)/(app|features)(/|$)", message: "Shared code may not use features." }],
  ),
  ...features.map((name) => {
    const others = features.filter((other) => other !== name).join("|");
    return restrict(
      [`src/features/${name}/**/*.{ts,tsx}`],
      [
        {
          regex: `^(@/features|\\.\\.(/\\.\\.)*(/features)?)/(${others})(/|$)`,
          message: "Features may not import each other; compose them in src/app.",
        },
        { regex: "(^@|\\.\\.)/app(/|$)", message: "Features may not import pages." },
      ],
    );
  }),
];

const config = [
  { ignores: [".next/**", "next-env.d.ts", "src/contracts/api.gen.ts"] },
  ...next,
  ...typescript,
  ...boundaries,
];

export default config;
