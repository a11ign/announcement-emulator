export type Box = { left: number; top: number; right: number; bottom: number; };

export type Shown = { left: Box | null; moved: boolean; };

export type PartOfResult = { element: Element | null; own: Element | Range | null; isText: boolean; };

export type PageWithScrolled = { __aeScrolled?: Map<Element, { left: number; top: number; }>; };

export type WithinOptions = { isBackwards: boolean; };
