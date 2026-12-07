"""Reconcile the Public Safety profile's radio and CPS menus; retain wire IDs."""
import re

def replace_once(s, old, new):
    if s.count(old) != 1:
        raise RuntimeError("Unexpected menu anchor: " + old[:90])
    return s.replace(old, new, 1)

def firmware(root):
    p = root/'core/ui/ui_menus.c'
    s = p.read_text()
    # Keep enum values, service offset arithmetic and all selection dispatch intact.
    # Single order table is used for both count and lookup so keypad shortcuts,
    # spoken focus and the item opened cannot disagree.
    a = s.index('static uint16_t tools_count(void)')
    b = s.index('static const char *tools_hint(void)', a)
    s = s[:a] + '''// Public Safety tools: field operations first; maintenance last.
static const uint8_t hh_tool_order[] = {
    T_SCAN, T_HH_WX, T_TEAMTRACK, T_POSITION, T_APRS, T_HH_FM,
    T_HH_MARINE, T_HH_FRS, T_HH_GMRS, T_HH_MURS,
    T_ROAM, T_TONE_SCAN, T_RSSI_GRAPH, T_MONITOR_SCAN, T_NXDN_CHMAP,
    T_ZONE_OFFER, T_RX_EXT, T_BATTERY, T_DIAG,
    T_HOTSPOT, T_USB_NET, T_SFR, T_ZONE_SCAN, T_VFO_SCAN_LOW,
    T_VFO_SCAN_HIGH, T_CW, T_SATELLITE
};
_Static_assert(sizeof hh_tool_order / sizeof hh_tool_order[0] == T_COUNT,
               "Tool order must account for every tool");

static uint16_t tools_count(void)
{
    uint16_t n = 0;
    for (unsigned i = 0; i < sizeof hh_tool_order / sizeof hh_tool_order[0]; i++)
        if (tool_shown(hh_tool_order[i]))
            n++;
    return n;
}

''' + s[b:]
    s = replace_once(s, '''for (uint16_t i = 0; i < T_COUNT; i++) {
		if (tool_shown(i) && row-- == 0)
			return i;
	}''', '''for (unsigned i = 0; i < sizeof hh_tool_order / sizeof hh_tool_order[0]; i++) {
        uint16_t tool = hh_tool_order[i];
        if (tool_shown(tool) && row-- == 0)
            return tool;
    }''')
    p.write_text(s)

def cps(root):
    count = 0
    for base in (root/'tools/site-overlay', root/'build/current/build/site', root/'build/current/site'):
        for p in sorted(base.rglob('modes.js')):
            if p.parent.name != 'codeplug': continue
            count += 1
            s = p.read_text()
            if 'HH_PUBLIC_SAFETY_MENU' not in s:
                s = replace_once(s, 'if (features == null) return KINDS.slice();',
                                'if (features == null) return KINDS.filter((k) => k.id !== 7); // HH_PUBLIC_SAFETY_MENU')
                for old in (
                    'return KINDS.filter((k) => k.id === 11 || have.includes(k.feature) || m.channels.some((c) => c.kind === k.id));',
                    'return KINDS.filter((k) => have.includes(k.feature) || m.channels.some((c) => c.kind === k.id));',
                ):
                    if old in s:
                        s = replace_once(s, old, 'return KINDS.filter((k) => k.id !== 7 && (k.id === 11 || k.id === 12 || have.includes(k.feature) || m.channels.some((c) => c.kind === k.id)));')
                        break
                else:
                    raise RuntimeError("Unrecognized CPS mode filter: " + str(p))
                s = replace_once(s, '=> features == null || featureList(features).includes(kindRow(id)?.feature);',
                                '=> id !== 7 && (features == null || featureList(features).includes(kindRow(id)?.feature));')
                p.write_text(s)
        for p in sorted(base.rglob('views.js')):
            if p.parent.name != 'editor': continue
            s = p.read_text()
            if 'HH_PUBLIC_SAFETY_MENU' in s: continue
            s = replace_once(s, 'out.push([`k${r.kind}`, kindText(r.kind, t)]);',
                            'out.push([`k${r.kind}`, r.kind === 7 ? "Unsupported mode" : kindText(r.kind, t)]);')
            a = s.index('\t\tdmr({ group: t("editor.form.sfr") }),')
            b = s.index('\n\t];', a)
            s = s[:a] + '\t\t// HH_PUBLIC_SAFETY_MENU: SFR settings hidden; existing bytes preserved.\n' + s[b:]
            # Strip the now-unused local renderer helper (keep the record schema).
            s,n = re.subn(r'^\tconst sfr = .*\n', '', s, flags=re.M)
            if n != 1: raise RuntimeError('SFR form helper mismatch')
            p.write_text(s)
        for p in sorted(base.rglob('channelmodes.js')):
            if p.parent.name != 'codeplug': continue
            s = p.read_text()
            if 'HH_PUBLIC_SAFETY_MENU' in s: continue
            s = replace_once(s, 'if (features != null && !radioRuns(features, c.kind)) warn',
                            'if ((c.kind === 7 || features != null) && !radioRuns(features, c.kind)) warn')
            s = replace_once(s, 'for (const c of m.channels) {\n\t\tif (!c.kind) continue;\n\t\tconst row = kindRow(c.kind);',
                            'for (const c of m.channels) {\n\t\t// HH_PUBLIC_SAFETY_MENU: flag legacy data, never silently discard it.\n\t\tif (c.sfr) warn("channels", c, "mode", "mode_not_in_radio", { mode: "Single-freq repeater" });\n\t\tif (!c.kind) continue;\n\t\tconst row = kindRow(c.kind);')
            p.write_text(s)
        # Update imports for the entire ES module graph and entry points. Also
        # update app.js entry so a cached app can't request old dependencies.
        for p in list(base.rglob('*.html')) + list(base.rglob('*.js')):
            s = p.read_text()
            new = re.sub(r'((?:editor/app|editor/views|editor/modesview|codeplug/modes|codeplug/channelmodes|(?<=/)app|(?<=/)views|(?<=/)modesview|(?<=/)modes|(?<=/)channelmodes)\.js)(?:\?v=[\w.-]+)?',r'\1?v=0935-menu',s)
            if new != s: p.write_text(new)
    if not count: raise RuntimeError('No CPS mode registry found')
    print(f'Public Safety CPS menu profile applied to {count} site registries.')
