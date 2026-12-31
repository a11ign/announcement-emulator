export declare const ARCHIVE_URL: string;
export declare const ARCHIVE_SHA256: string;
export declare const FONTS_FOLDER: string;
export declare const HOME_FOLDER: string;
export declare function boxFontsConfig(options?: { folder?: string; url?: string; sha256?: string; retryWaitsMs?: number[]; tryTimeoutMs?: number }): Promise<string>;
