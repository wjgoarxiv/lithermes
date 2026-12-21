const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { configHasLitHermes, readConfig } = require("./config");
const { widgetSource } = require("./tuiCard");

// The rules are the TUI card's own, so this line and every surface agree.
const rules = () => import(pathToFileURL(widgetSource).href);

// The two surfaces are the goal card of `hermes --tui` and the classic CLI's HUD card. Both come with
// the plugin, and the second has no switch of its own.
function surfaceOn(home) {
  return fs.existsSync(path.join(home, "plugins", "lithermes")) && configHasLitHermes(readConfig(home));
}

// Why this terminal shows a plain card, as [reason, fix]. Only a terminal's own environment can say so.
function plainTerminal(env) {
  if ("NO_COLOR" in env) return ["NO_COLOR is set here", "start Hermes without it"];
  if (env.TERM === "dumb") return ["TERM=dumb", "start Hermes in a full-colour terminal"];
  if (!/truecolor|24bit/i.test(env.COLORTERM || "") && !/direct/i.test(env.TERM || "")) return ["this terminal reports fewer colours", "start Hermes in a full-colour terminal"];
  if (!/^(?:|.*utf-?8.*)$/i.test(env.LC_ALL || env.LC_CTYPE || env.LANG || "")) return ["this locale is not UTF-8", "set LANG to a UTF-8 locale"];
  return ["this terminal reports a light ground", "use a dark ground"];
}

/**
 * The one line that closes an install, an update and a doctor run. `fontWhy` says why the install added no font.
 * Auto is the only choice: the line never asks for one. The one escape is LITHERMES_HUD_GLYPHS=square.
 */
async function roundEndsLine({ home, env = process.env, stream = process.stdout, platform = process.platform, fontWhy = null, hasIconFont = null }) {
  const widget = await rules();
  const square = (reason, fix) => `ROUND_ENDS: square (${reason.replace(/;/g, ",")}; ${fix})`;
  if (!surfaceOn(home)) return square("no surface enabled", "run the install");
  if (widget.squareAsked(env)) return square("LITHERMES_HUD_GLYPHS is square", "unset it");
  if (stream.isTTY && !widget.isRich(env)) return square(...plainTerminal(env));
  if (widget.hasRoundCaps(env, () => false)) return `ROUND_ENDS: ready${stream.isTTY ? "" : " in a dark full-colour terminal"}`;
  if (!widget.hasRoundCaps(env, () => true)) return square("SSH, so the fonts here are not the ones on screen", "run Hermes in a terminal on the machine you sit at");
  if ((hasIconFont || widget.hasIconFont)(env)) {
    return "ROUND_ENDS: check (an icon font is here, and this terminal is not known to draw the ends itself; "
      + "show your user \"\ue0b6 LIT \ue0b4\" and, if both ends are boxes, add the icon font as a second font of the terminal, as the install guide says)";
  }
  if (fontWhy) return square(`font not installed: ${fontWhy}`, "run the install again while online");
  if (platform === "win32") return square("Windows console", "start Hermes in Windows Terminal");
  return square("no icon font", "run the install again while online");
}

module.exports = { roundEndsLine, rules };
