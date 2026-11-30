// Rebuilds the site once a day so new Federal Register documents appear on the
// US trade rules page. BUILD_HOOK_URL is set in Netlify under
// Site configuration > Environment variables.
export default async () => {
  const hook = process.env.BUILD_HOOK_URL;
  if (!hook) {
    console.log("BUILD_HOOK_URL is not set, so no rebuild was started.");
    return;
  }
  const res = await fetch(hook, { method: "POST" });
  console.log(`Daily rebuild requested: HTTP ${res.status}`);
};

// 11:17 UTC each day, the time the GitHub workflow used.
export const config = { schedule: "17 11 * * *" };
