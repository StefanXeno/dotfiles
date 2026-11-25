-- General mappings. Plugin mappings live with their plugin in lua/plugins/; Alt + h/j/k/l is in
-- config/navigation.lua. Press <Space> and wait to see everything in which-key.
local map = vim.keymap.set

map("i", "jk", "<Esc>")
map("i", "<C-c>", "<Esc>")
map("n", "<Esc>", "<cmd>nohlsearch<CR>", { desc = "Clear search highlight" })

-- Keep the cursor centered when scrolling half pages
map("n", "<C-d>", "<C-d>zz")
map("n", "<C-u>", "<C-u>zz")

-- Paste over a selection without losing the yanked text
map("v", "<leader>p", '"_dP', { desc = "Paste without yanking the selection" })

map("n", "<leader>ed", vim.diagnostic.open_float, { desc = "Show diagnostic [E]rror messages" })
map("n", "<leader>q", vim.diagnostic.setloclist, { desc = "Open diagnostic [Q]uickfix list" })

-- Buffers (the tabs at the top). [b / ]b switch buffers (Neovim default), a click works too.
map("n", "<leader>bd", function()
  local buf = vim.api.nvim_get_current_buf()
  vim.cmd("bprevious")
  vim.cmd("bdelete " .. buf)
end, { desc = "[B]uffer [D]elete (close the tab)" })
