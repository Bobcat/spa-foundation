# spa-foundation

Build a single-page app with a responsive sidebar, browser navigation and reusable controls.
Use the full shell or add individual features, such as a file picker or a draggable divider, to an existing app.
The package uses plain JavaScript and CSS with no runtime dependencies or build step.

## Index

[Live demos](#live-demos) · [Package](#package) · [Features](#features) · [API](#api-overview) · [Repository layout](#repository-layout) · [Themes](#theme-presets) · [Mobile](#mobile-layout) · [Verification](#verification) · [License](#license)

## Live Demos

- [Feature demo](https://omniscripta.com/spa-foundation/examples/feature-demo/) shows the shell, routes, dialogs and core line counts.
- [File picker](https://omniscripta.com/spa-foundation/examples/file-picker/) lets you compare file selection on your device. Button B calls `pickFiles()`. The demo never uploads files.

## Package

This repository contains the `@spa-foundation/core` package.

- JavaScript entry: `@spa-foundation/core`
- CSS entries: `@spa-foundation/core/base.css`, `@spa-foundation/core/shell.css`, `@spa-foundation/core/preset-classic.css`, `@spa-foundation/core/preset-modern.css`, `@spa-foundation/core/preset-dark.css`
- Module format: ES modules
- Runtime dependencies: none

## Features

- **Routing:** Mounts route views into a single host container and keeps navigation inside the SPA.
- **Shell State:** Tracks shell state such as sidebar open and closed states, including mobile layout.
- **Persistence:** Persists selected theme and shell state across page refreshes.
- **Dialogs:** Handles dialog open and close lifecycle, including draggable dialog behavior.
- **Keyboard Shortcuts:** Binds keyboard shortcuts to routes.
- **Presets & CSS:** Provides base CSS and visual presets for the application shell.
- **Split Pane** adds a draggable divider between two panes supplied by your app. Users can also resize with the arrow keys and double-click to restore the default width.
- **File Picker** lets users choose one or more local files. Your app decides what to do with them.

## API Overview

- `RouterCore`: Hash-router handling view mounting and browser history.
- `ShellState`: State primitive managing the sidebar and responsive layout states.
- `DialogService`: Service to programmatically open and close dialogs.
- `ModalController` & `createDialogDragController`: Primitives to attach backdrop, escape-key, and drag-to-move behaviors to custom dialog DOM nodes.
- `createShellPersistence`: Synchronizes shell state and theme selections with LocalStorage.
- `bindSplitPane(handle, options)` sets `--split-width` on the handle's parent grid. Use it for the right column, for example `grid-template-columns: minmax(0, 1fr) var(--split-width, 50%)`. See the [Split Pane example](examples/feature-demo/views/index.js) for markup and keyboard support.
  - `minLeft` and `minRight` set the minimum widths in pixels. Both default to 100.
  - Supply a `storageKey` to remember the right pane's width in `localStorage`. Call the returned function when removing the view.
- Call `await pickFiles()` from a click handler to get an array of `File` objects. Cancelling returns an empty array.
  - `multiple: true` allows more than one file.
  - `preferFileSystem: false` always uses a standard file input. By default the picker uses `showOpenFilePicker()` when available.

## Repository Layout

- `core/`: package source, exported CSS, and preset assets
- `examples/feature-demo/`: no-build example app used in the live demo
- `examples/file-picker/` compares the shared picker with standard HTML file inputs.

## Theme Presets

You can switch presets at runtime or create your own from the template.

- **Modern**: Light background with dock-style sidebar icons and subtle borders.
- **Dark** uses the Modern layout with a dark palette.
- **Classic**: Standard material dashboard layout with contrasting sidebar and active states.
- **Custom**: A `preset-custom.css.template` file is included as a starting point to define your own project-specific design tokens.

## Mobile Layout

The shell adapts to mobile screens below 600px, turning the sidebar into a fixed top bar with an off-canvas menu.

## Verification

The package has no automated test runner. Serve the repository root over HTTP and open `/examples/feature-demo/#split`.
Drag the divider, reload and check that the width is preserved. Double-click to reset it.
In `/examples/file-picker/`, use button B to select files and then try cancelling.

## License

The code is licensed under the [Apache License, Version 2.0](LICENSE).
The Modern and Dark presets load the bundled Inter font, distributed under the [SIL Open Font License, Version 1.1](core/assets/inter/LICENSE.txt).
