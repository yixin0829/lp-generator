import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { clientIpHeaders } from "../api/_clientIp.js";
import feedbackHandler from "../api/v1/feedback.js";
import lpHandler from "../api/v1/lp/[topic].js";

describe("clientIpHeaders", () => {
  it("reads x-real-ip from Fetch headers", () => {
    const headers = new Headers({ "x-real-ip": "203.0.113.7" });
    expect(clientIpHeaders(headers)).toEqual({ "X-Client-IP": "203.0.113.7" });
  });

  it("falls back to the first x-forwarded-for entry from Node headers", () => {
    const headers = { "x-forwarded-for": " 203.0.113.7, 10.0.0.1" };
    expect(clientIpHeaders(headers)).toEqual({ "X-Client-IP": "203.0.113.7" });
  });

  it("sends nothing when the address is unknown", () => {
    expect(clientIpHeaders(new Headers())).toEqual({});
    expect(clientIpHeaders({})).toEqual({});
  });
});

describe("proxies forward the client address", () => {
  beforeEach(() => {
    vi.stubEnv("BACKEND_BASE_URL", "https://backend.example");
    vi.stubEnv("BACKEND_API_KEY", "test-key");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("{}", { status: 200 })),
    );
  });
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
  });

  it("edge proxy (feedback)", async () => {
    await feedbackHandler(
      new Request("https://site.example/api/v1/feedback", {
        method: "POST",
        headers: { "x-real-ip": "203.0.113.7" },
        body: '{"text":"hi"}',
      }),
    );
    expect(fetch.mock.calls[0][1].headers).toMatchObject({
      "X-API-Key": "test-key",
      "X-Client-IP": "203.0.113.7",
    });
  });

  it("node proxy (learning path)", async () => {
    const res = {
      status: vi.fn().mockReturnThis(),
      setHeader: vi.fn().mockReturnThis(),
      json: vi.fn().mockReturnThis(),
      send: vi.fn().mockReturnThis(),
    };
    await lpHandler(
      {
        method: "GET",
        url: "/api/v1/lp/rust",
        headers: { "x-real-ip": "203.0.113.7" },
      },
      res,
    );
    expect(fetch.mock.calls[0][1].headers).toMatchObject({
      "X-Client-IP": "203.0.113.7",
    });
  });
});
