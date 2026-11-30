# Cybrot add-on development

Cybrot keeps case creation, storage, and shared records in the core. Optional screens and feature modules live under `addons/<addon-id>/`. Add-ons load when Cybrot starts and use a small versioned interface so new features can be added without editing the case core.

## Add-on folder

```text
addons/my_feature/
  plugin.json
  plugin.py
```

`plugin.json` declares `id`, `name`, `version`, `api_version` (currently `1`), and `description`. `plugin.py` must expose `create_plugin()` and return an object with a `create_page(parent, context)` method. The method should add widgets to `parent`. An optional `refresh()` method is called when the current case changes.

## Context API

- `context.get_case()` returns current case metadata or `None`.
- `context.case_directory()` returns the open case path or `None`.
- `context.notify(title, message)` shows a standard information dialog.
- `context.refresh_case()` refreshes the core case overview and other add-on pages.
- `context.choose_files()` opens the standard file picker.

Add-ons can import stable services from `cybrot.case_store`. Keep new optional workflows in the add-on folder; put shared data formats, case storage, migrations, and APIs in the core package. Update `PLUGIN_API_VERSION` only when an incompatible add-on interface change is necessary.

## Installing and updating

Close Cybrot, copy the add-on folder into the `addons` directory next to `Cybrot.exe`, and start the app. Use the Add-ons tab to enable or disable a module; restart to apply. Keep a backup of the add-on folder before replacing it. Add-on Python code runs with the current Windows account's permissions, so install only code from sources you trust.

## Core changes

Core changes belong under `cybrot/`. Keep UI code in `cybrot/ui/`, case storage and shared services in `cybrot/`, and preserve documented database schema versions when changing case formats. Existing cases should receive explicit migrations instead of being silently recreated.
