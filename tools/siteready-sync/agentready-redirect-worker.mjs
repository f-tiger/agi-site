// Zero-KV 301 consolidation Worker for agentready.agiscorecard.com -> siteready.agiscorecard.com
// Preserves ?url= deep-scan parameters, serves cached /api/stats, and returns 410 on /api/verify.

const TARGET_ORIGIN = "https://siteready.agiscorecard.com";

export default {
  async fetch(request) {
    const incoming = new URL(request.url);
    const pathname = incoming.pathname || "/";

    if (pathname === "/api/stats") {
      return new Response(
        JSON.stringify({
          ok: true,
          consolidated: true,
          canonical: `${TARGET_ORIGIN}/`,
        }),
        {
          status: 200,
          headers: {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "public, max-age=3600, s-maxage=86400",
          },
        }
      );
    }

    if (pathname === "/api/verify" || pathname.startsWith("/api/verify/")) {
      return new Response(
        JSON.stringify({
          ok: false,
          code: "consolidated",
          canonical: `${TARGET_ORIGIN}/`,
          message: "AgentReady has consolidated into https://siteready.agiscorecard.com — run instant WCAG 2.2 AA & llms.txt checks there.",
        }),
        {
          status: 410,
          headers: {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "public, max-age=3600",
          },
        }
      );
    }

    const mappedPath =
      pathname === "/" ||
      pathname === "/pricing" ||
      pathname === "/privacy" ||
      pathname === "/terms" ||
      pathname === "/llms.txt" ||
      pathname === "/pricing.md"
        ? pathname
        : "/";

    const dest = new URL(mappedPath, TARGET_ORIGIN);
    dest.search = incoming.search;

    return new Response(null, {
      status: 301,
      headers: {
        Location: dest.toString(),
        "Cache-Control": "public, max-age=3600",
      },
    });
  },
};
