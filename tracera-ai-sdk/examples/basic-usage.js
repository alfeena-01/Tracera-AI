"use strict";

const TraceraAI = require("@hannajasmine/tracera-ai-sdk");

async function main() {
  const tracera = new TraceraAI({
    baseURL: process.env.TRACERA_BASE_URL,
    accessToken: process.env.TRACERA_ACCESS_TOKEN,
  });

  const result = await tracera.analyzeTransaction({
    transactionId: `demo-${Date.now()}`,
    transactionType: "TRANSFER",
    amount: 50_000,
    sender: "USER001",
    receiver: "USER002",
    oldBalanceOrg: 60_000,
    newBalanceOrig: 10_000,
    oldBalanceDest: 1_000,
    newBalanceDest: 51_000,
  });

  console.log(result);
}

main().catch((error) => {
  console.error("Tracera request failed:", error.message);
  process.exitCode = 1;
});
