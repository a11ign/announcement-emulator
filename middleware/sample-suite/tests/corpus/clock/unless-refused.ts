/** Whether `work` was done. For what the browser may refuse because it is over by itself (a request the page has given up, a page that has closed), and for a failure that another `await` of `work` tells. */
export async function unlessRefused(work: Promise<unknown>): Promise<boolean> {
  try {
    await work;
    return true;
  } catch {
    return false;
  }
}
