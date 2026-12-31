export type Pressed = { type: string; key: string; cancelled: boolean; };
// What a test attaches as `test-field.json`. `unfocused`: neither the field nor anything around it takes the focus.

export type FieldReach = { reached: "none" | "focused" | "unfocused"; };
