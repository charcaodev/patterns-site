# Patterns

<p>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/inorder-traversal.png">
    <img src="docs/images/inorder-traversal.gif" alt="Patterns walks through an inorder traversal of a seven-node binary tree, then shows a Python solution passing all 13 tests.">
  </picture>
</p>

Choose **Learn** on a topic, problem list, or roadmap to step through a worked example for each pattern. The diagrams work offline.

To try the demo, open **Trees → Learn → Traversal basics**. Press **Play**, then choose **Solve** next to **Binary Tree Inorder Traversal**.

## Choose your setup

### Python and JavaScript

You can practice Python and JavaScript from the source checkout without a GitHub Releases archive.

1. From the repository folder, run `python3 -m http.server 8765 --directory site`.
2. Open [http://127.0.0.1:8765](http://127.0.0.1:8765), pick a problem, and choose Python or JavaScript.

JavaScript runs in your browser. Python also runs in your browser and downloads its runtime when it first loads. Use the bundled archive below if you need Python to work offline from the first run.

### Java and C++

Download a release archive to run Java or C++ without installing a compiler. The archive also includes offline Python and JavaScript support.

1. Open [GitHub Releases](https://github.com/charcaodev/patterns-site/releases/latest).
2. Under **Assets**, download the archive for your computer.

   | Computer | File |
   | --- | --- |
   | Windows (x64) | `Patterns-windows-x86_64.zip` |
   | Mac with Apple Silicon (M-series) | `Patterns-macos-aarch64.tar.gz` |
   | Mac with an Intel processor | `Patterns-macos-x86_64.tar.gz` |
   | Linux (x64) | `Patterns-linux-x86_64.tar.gz` |

3. Extract the entire archive.
4. Start Patterns from the extracted folder.
   - **Windows** — double-click `Patterns.exe`.
   - **macOS or Linux** — open a terminal in that folder and run `./Patterns`.
5. Your browser should open [http://127.0.0.1:8765](http://127.0.0.1:8765). Pick a problem and choose Python, JavaScript, Java, or C++.

Keep the launcher open while you practice. The address points to your own computer. After downloading, you can run all four languages offline without installing any language tools.

## Back up and restore progress

On the homepage, **Export progress** downloads a JSON file with completed problems, code drafts for each language, and custom inputs. Keep the file private. **Import progress** merges it with your current work. If drafts conflict, you can replace them with the imported versions or cancel the entire import. Refresh other open tabs after importing.

The offline launcher saves automatically to `~/.patterns-site/progress.json` in your user home folder, outside the app directory. You can replace the app or change its port and keep your progress. On first launch, the app adds browser entries missing from the file. Existing file entries take priority. To migrate from an older version, start with the same browser profile and address or export from the old address first.

A plain static server saves only in the current browser profile and site address. Export before switching browsers, clearing site data, or changing addresses. To enable file saving from a source checkout, use `python3 offline/launcher.py` instead of the static server.

## Work on the project

- [Development and release instructions](docs/development.md)
- [MIT license](LICENSE)
