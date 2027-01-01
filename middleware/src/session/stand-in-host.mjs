/** A program with one session and no handling of signals of its own: it says that it has launched, and stays. */
const { foresay } = await import("../core.ts");

await foresay.launch(JSON.parse(process.argv[2]));
console.log("launched");
setInterval(() => {}, 1000);
