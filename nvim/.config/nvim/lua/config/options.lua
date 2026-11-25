-- Editor options (see :help vim.opt)
local opt = vim.opt

opt.number = true
opt.relativenumber = true
opt.mouse = "a"
opt.ignorecase = true
opt.smartcase = true
opt.tabstop = 4
opt.shiftwidth = 4
opt.expandtab = true
opt.linebreak = true
opt.breakindent = true
opt.cursorline = true
opt.termguicolors = true

opt.showmode = false -- the mode is shown in lualine
opt.clipboard = "unnamedplus" -- yank and paste use the system clipboard
opt.undofile = true -- undo history survives closing a file
opt.signcolumn = "yes" -- always show the gutter, so git and diagnostic signs do not shift the text
opt.updatetime = 250
opt.timeoutlen = 300
opt.splitright = true
opt.splitbelow = true
opt.list = true
opt.listchars = { tab = "» ", trail = "·", nbsp = "␣" }
opt.inccommand = "split" -- preview :s substitutions
opt.scrolloff = 10
opt.hlsearch = true

-- Briefly highlight yanked text
vim.api.nvim_create_autocmd("TextYankPost", {
  group = vim.api.nvim_create_augroup("highlight-yank", { clear = true }),
  callback = function()
    vim.hl.on_yank()
  end,
})

-- Show the diagnostic message after jumping with [d / ]d
vim.diagnostic.config({
  jump = {
    on_jump = function(_, bufnr)
      vim.diagnostic.open_float({ bufnr = bufnr, scope = "cursor", focus = false })
    end,
  },
})
