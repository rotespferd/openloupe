# Loupedeck protocol reference

`src/openloupe/protocol.py` adapts protocol framing, commands, display geometry and
the handshake from [foxxyz/loupedeck](https://github.com/foxxyz/loupedeck).

MIT License

Copyright (c) 2021 foxxyz (Ivo Janssen <hello@ivo.la>)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

# Bundled icon catalogs

Phosphor Core 2.1.1 (Bold): https://github.com/phosphor-icons/core — MIT.
The full license is in `openloupe/resources/icons/phosphor/LICENSE`.

Simple Icons 16.41.0: https://github.com/simple-icons/simple-icons — project CC0.
This does not imply that individual brand icons are CC0. Individual source URLs,
available licenses, aliases and brand guidelines are preserved in each catalog
entry's `upstream` data. Read the bundled `simple-icons/DISCLAIMER.md` and
`simple-icons/LICENSE.md`; trademarks and brand guidelines remain applicable.

`openloupe/resources/icons/manifest.json` records pinned archives, SHA-256 checksums,
versions and file counts. `scripts/import_icons.py` deliberately imports local
archives; application startup and package builds never download icon resources.

# jeepney

OpenLoupe uses [jeepney](https://gitlab.com/takluyver/jeepney) under Linux to talk to
the desktop over D-Bus. It is installed as a separate package and not bundled.

The MIT License (MIT)

Copyright (c) 2017 Thomas Kluyver

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
