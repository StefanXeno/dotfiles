# Neovim Cheatsheet

Leader is **Space**. Press `Space` and wait to see every leader key in which-key.
Config: `nvim/.config/nvim/` (`lua/config/` for options and keys, `lua/plugins/` one file per topic).

## Files and search

| Action | Keys | What it does |
|---|---|---|
| File explorer | `Space` + `e` | Toggle the neo-tree sidebar; it follows the open file |
| Find file | `Space` + `s` + `f` | Fuzzy-find a file in the working directory (like Ctrl+P in VS Code) |
| Search text | `Space` + `s` + `g` | Live grep in the working directory (like Ctrl+Shift+F) |
| Search word under cursor | `Space` + `s` + `w` | Grep for the word under the cursor |
| Open buffers | `Space` + `Space` | Pick one of the open files |
| Recent files | `Space` + `s` + `.` | Pick a recently opened file |
| Search in file | `Space` + `/` | Fuzzy-search the current file |
| Resume last search | `Space` + `s` + `r` | Reopen the last telescope picker |
| Search help / keymaps | `Space` + `s` + `h` / `Space` + `s` + `k` | Search Neovim help or all key mappings |

## Buffers (tabs) and windows

| Action | Keys | What it does |
|---|---|---|
| Next / previous tab | `]` + `b` / `[` + `b` | Switch to the next or previous buffer (or click the tab) |
| Close tab | `Space` + `b` + `d` | Close the current buffer |
| Move between splits | `Alt` + `h`/`j`/`k`/`l` | Next split in that direction, at the edge the tmux pane or Hyprland window |
| Split | `:vsplit` / `:split` | Split the window vertically or horizontally |

## Code (LSP)

| Action | Keys | What it does |
|---|---|---|
| Go to definition | `g` + `d` | Jump to where the symbol is defined |
| Find references | `g` + `r` | List every use of the symbol |
| Go to implementation | `g` + `I` | Jump to the implementation |
| Hover docs | `K` | Show the documentation of the symbol under the cursor |
| Rename | `Space` + `r` + `n` | Rename the symbol in every file |
| Code action | `Space` + `c` + `a` | Quick fixes and refactorings (like the light bulb in VS Code) |
| Document symbols | `Space` + `d` + `s` | Functions, classes and variables of this file |
| Next / previous problem | `]` + `d` / `[` + `d` | Jump to the next diagnostic and show its message |
| Show problem | `Space` + `e` + `d` | Show the diagnostic message under the cursor |
| All problems | `Space` + `s` + `d` | Search the diagnostics of all open files |
| Format | `:w` | Saving formats the file (stylua, shfmt, otherwise the language server) |
| Manage language servers | `:Mason` | Install, update or remove servers and formatters |

## Editing

| Action | Keys | What it does |
|---|---|---|
| Accept completion | `Enter` or `Ctrl` + `y` | Insert the selected suggestion |
| Next / previous suggestion | `Ctrl` + `n` / `Ctrl` + `p` | Move through the completion popup |
| Open completion | `Ctrl` + `k` | Show suggestions without typing |
| Comment line | `g` + `c` + `c` | Toggle a comment on the line (`gc` + motion or selection for more) |
| Paste over selection | `Space` + `p` (visual mode) | Replace the selection and keep the yanked text |
| Leave insert mode | `j` + `k` or `Ctrl` + `c` | Same as Esc |
| Clear search highlight | `Esc` | Remove the highlight of the last search |

## Plugins

| Task | Command | What it does |
|---|---|---|
| Plugin manager | `:Lazy` | Show plugins; `U` updates them and the pins in `lazy-lock.json` |
| Update parsers | `:TSUpdate` | Update the treesitter parsers |
| Health check | `:checkhealth` | Find missing tools or broken plugins |
