-- Leader must be set before lazy.nvim loads
vim.g.mapleader = " "
vim.g.maplocalleader = " "

-- Bootstrap lazy.nvim
local lazypath = vim.fn.stdpath("data") .. "/lazy/lazy.nvim"
if not vim.uv.fs_stat(lazypath) then
  vim.fn.system({
    "git",
    "clone",
    "--filter=blob:none",
    "--branch=stable",
    "https://github.com/folke/lazy.nvim.git",
    lazypath,
  })
end
vim.opt.rtp:prepend(lazypath)

require("config.options")
require("config.keymaps")
require("config.navigation")

-- Plugins: one file per topic in lua/plugins/ (pinned in lazy-lock.json)
require("lazy").setup({ { import = "plugins" } }, {
  change_detection = { notify = false },
  rocks = { enabled = false }, -- no plugin here needs luarocks
})
