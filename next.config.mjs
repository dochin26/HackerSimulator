export default {
  agentRules: false,
  experimental: { agentUpgrade: false },
  devIndicators: false,
  async rewrites() {
    return [
      { source: "/api/plays/:path*", destination: "http://127.0.0.1:8000/plays/:path*" },
    ];
  },
};
