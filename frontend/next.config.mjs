/** @type {import('next').NextConfig} */
const nextConfig = {
  agentRules: false,
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  experimental: {
    agentUpgrade: false,
    // Pages are drawn in the browser once the account and language are known, so this development check cannot see them.
    instantInsights: { validationLevel: "manual-warning" },
  },
};

export default nextConfig;
