# README artwork

The outlined ASCII mark preserves the copyable LitHermes banner. Its glyph paths
use JetBrains Mono; the original [SIL Open Font License notice](./JetBrainsMono-OFL.txt)
is retained alongside the SVG.

The two local [Shields](https://shields.io/) badges describe the source candidate and
MIT license. They do not query npm or claim a published release or passing CI. The
candidate badge uses dark lettering on orange for readable contrast.

The navigation uses these two Lucide icons, with their strokes changed to Ignition
lime. Their geometry comes from the pinned upstream revision:

- [book-open](https://github.com/lucide-icons/lucide/blob/2bfb9bb1bae5d74f6a9f81640ddd8bccc2c71860/icons/book-open.svg)
- [shield-check](https://github.com/lucide-icons/lucide/blob/2bfb9bb1bae5d74f6a9f81640ddd8bccc2c71860/icons/shield-check.svg)

The complete upstream [Lucide and Feather license notices](./Lucide-LICENSE.txt)
accompany the icons. These documentation assets are outside the installer package.

The current landing pages open with one motion cover: a terminal in the sunset look with the
LitHermes goal card, a pixel LITFAMILY wordmark and a striped half-sunk sun.
`../cover-motion.webp` is the 960×640 looping animated WebP (1,137,162 bytes, SHA-256
`481c35e4d4627c0c8b75fc37a7efca2fb84d847111d44335f9e691931a70a1d9`), and
`../cover-motion-still.webp` is its still, served when reduced motion is
preferred (63,534 bytes, SHA-256
`78cefba2faa25d190a02b0c356ac0a80ef6ab9f20b5f2b8a188e930b5efc4989`). The package copies
under `readme-assets/` are byte-identical. These WebPs are local candidate assets, not proof of npm or GitHub availability.

## Showcase

`../showcase/` holds the pictures in the "What you see" section of the landing pages and in the reference pages: the installer's
question and receipt cards, the goal card and its toast, the Ink TUI card, the `lit now` cards, and the parked-step
messages and list. Each is drawn from the product's own output, in a scratch Hermes home or from sample data,
and encoded as WebP. The goal cards are the card code's own rows for a made-up CSV project. `tern-chats.webp` is a screen capture of the real Tern app with three real `hermes --tui` chats in a scratch Hermes home, answered by a scripted model on this computer; the window sits on a soft background. The folder sits outside the installer package and the npm card does not embed it.
`../social-preview.png` is the 1280×640 picture GitHub shows when the repository is linked; it is not packed either.

## Motion promo

`../promo/` holds two 23 second films about LitHermes, one with English lines (`promo.mp4`) and one with Korean lines (`promo-ko.mp4`). Each is 1920×1080 at 60 fps with a generated music bed (3,163,030 and 3,097,939 bytes). The silent looping previews shown on the tour pages are 960×540 at 30 fps (`promo-preview.webp`, 1,131,232 bytes, and `promo-preview-ko.webp`, 1,087,636 bytes). Each film also has a poster, which is its terminal frame, and a reduced-motion still, which is its closing frame; the previews, posters and stills are all WebP. The films were written as a treatment first, drawn as a web page and captured frame by frame. The two pages and their treatments sit in `../promo/source/`, with the copy in a `COPY` object at the top of each page; to render one again, place its page as `stage/index.html` and its treatment as `treatment.json` in an empty folder and run the stage command of the lit-typographic-motion skill on that folder. The display and body type is Pretendard (SIL Open Font License 1.1, notice in `../promo/source/Pretendard-OFL.txt`) and the terminal text is MesloLGS NF (Apache License 2.0), both rendered into the pictures, so the repository carries no font files for them. Everything is original LitFamily artwork under the repository's [MIT license](../../../LICENSE). The films sit outside the installer package and the npm card does not embed them.

## Terminal screens

`../screens/` holds the five terminal pictures in the "What you will see on your first run" section of the tour pages, each in a dark and a light version at twice the display size. The install, doctor, start-and-stop and update-notice pictures are captured from the installer and from Hermes running in a scratch Hermes home, and the acknowledgement picture is built from the output of the plugin's own acknowledgement code; the captions on the pages say which is which. The terminal type is MesloLGS NF (Apache License 2.0), or JetBrains Mono (SIL Open Font License, the notice above) in the install, doctor and update-notice pictures, and the window labels use Pretendard (SIL Open Font License 1.1) or JetBrains Mono. Only the rendered pictures are kept, so the repository carries no font files for them. The folder sits outside the installer package.

## Diagrams and the plant drawing

`diagrams/` and `schematic/` hold the pictures of the skills, how-it-works and reference pages, drawn in the Tokyo Night colours, each in English and Korean and in a dark and a light version. `diagrams/` has three flow pictures as PNG: the core and the extensions, the route a `lit` request takes, and where the installer and the plugin write. `schematic/` has the same route drawn as a process plant, as a looping animated WebP and as a still PNG that the pages serve when reduced motion is preferred. The instrument tags and stream numbers in the plant are drawing conventions, not names in the product; every label beside them is a real hook, skill, tool or path. The type is Pretendard (SIL Open Font License 1.1) with the system monospace face, rendered into the pictures, so the repository carries no font files for them. Everything is original LitFamily artwork under the repository's [MIT license](../../../LICENSE). Both folders sit outside the installer package and the npm card does not embed them.
