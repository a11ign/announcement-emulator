/**
 * A program with one session: it says that it has launched, and stays. With a third argument it handles SIGINT itself, from before its launch and once: it drains,
 * says how that went and closes.
 */
const { foresay } = await import("../core.ts");

const held = {};
async function finish() {
  const { complete } = await held.session.drain();
  console.log(`drained ${complete}`);
  await held.session.close();
  clearInterval(held.stays);
}
if (process.argv[3]) process.once("SIGINT", finish);
held.session = await foresay.launch(JSON.parse(process.argv[2]));
console.log("launched");
held.stays = setInterval(() => {}, 1000);
