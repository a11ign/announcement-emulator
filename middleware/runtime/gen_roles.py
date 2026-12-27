"""Writes roles.json: Chromium's role numbers (ui/accessibility/ax_enums.mojom, the Role enum) and the names chrome.automation gives them.

`Accessibility.getFullAXTree` says `chromeRole` (the number) for each node, and the number is the one thing that is the same in every browser version of one milestone;
chrome.automation's `RoleType` is the enum's name with a lowercase first letter (kTextField -> textField). Run once, by hand, when the enum changes (`emu/gen_tables.py add <build>` says when it has):

    python3 gen_roles.py <ax_enums.mojom> > roles.json
    # the file: curl -fsSL "https://chromium.googlesource.com/chromium/src/+/refs/tags/<build>/ui/accessibility/ax_enums.mojom?format=TEXT" | base64 -d
"""
import json, re, sys


def roles_of(mojom):
    """{number as text: name} of every role of the Role enum in the text `mojom`, by number: what roles.json holds. A role the pattern did not read, or a number two roles have, is an error, not a gap."""
    body = re.search(r'^enum Role \{(.*?)^\};', mojom, flags=re.M | re.S)
    if not body: raise ValueError('ax_enums.mojom has no Role enum')
    code = re.sub(r'/\*.*?\*/|//[^\n]*', ' ', body.group(1), flags=re.S)
    entries = [entry.strip() for entry in code.split(',') if entry.strip()]
    found = [re.fullmatch(r'(?:\[[^\]]*\]\s*)*k([A-Za-z0-9]+)\s*=\s*(\d+)', entry) for entry in entries]
    unread = [entry for entry, m in zip(entries, found) if not m]
    if unread: raise ValueError(f'the Role enum has entries that are not read: {unread}')
    numbered = sorted((int(m.group(2)), m.group(1)) for m in found)
    if len({number for number, _ in numbered}) != len(numbered): raise ValueError('two roles of the Role enum have one number')
    return {str(number): name[0].lower() + name[1:] for number, name in numbered}


def serialized(roles):
    return json.dumps(roles, separators=(',', ':'))


if __name__ == '__main__': print(serialized(roles_of(open(sys.argv[1]).read())))
