export interface Viewport {
  width: number;
  height: number;
}

/**
 * The window size the agreement is measured at: the viewport of the fleet's maximised 1920x1080 Edge window, 1920 x 1009 at a device pixel ratio of 1 (`control:docs/fleet-reading-1920x1080.md`, A11-643).
 * It was recorded by the ten boxes that answered, not chosen: the 1080 px screen less the taskbar and the window's title bar.
 */
export const FLEET_VIEWPORT: Readonly<Viewport> = Object.freeze({ width: 1920, height: 1009 });

const FORM = "<width>x<height>, for example 1920x1009";

/** The size `W x H` or `WxH` names, with whole positive numbers: anything else says what it was given and what is expected. */
export function parseViewport(text: string): Viewport {
  const match = /^\s*(\d+)\s*x\s*(\d+)\s*$/i.exec(text);
  const width = Number(match?.[1]);
  const height = Number(match?.[2]);
  if (!match || !(width > 0) || !(height > 0)) throw new Error(`foresay: the viewport "${text}" is not a window size: write it as ${FORM}`);
  return { width, height };
}

/** A size given to the API: whole positive numbers, so that a mistake is found here and not as a page laid out at nothing. */
export function checkViewport(viewport: Viewport): Viewport {
  const { width, height } = viewport;
  if (!Number.isInteger(width) || !Number.isInteger(height) || width <= 0 || height <= 0) {
    throw new Error(`foresay: the viewport ${JSON.stringify(viewport)} is not a window size: width and height are whole numbers above 0, as in { width: 1920, height: 1009 }`);
  }
  return { width, height };
}
