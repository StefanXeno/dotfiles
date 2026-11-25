-- File explorer in a sidebar, like the VS Code explorer
return {
  "nvim-neo-tree/neo-tree.nvim",
  branch = "v3.x",
  dependencies = {
    "nvim-lua/plenary.nvim",
    "MunifTanjim/nui.nvim",
    "nvim-tree/nvim-web-devicons",
  },
  lazy = false, -- neo-tree loads lazily by itself and can replace netrw when opening a directory
  keys = {
    { "<leader>e", "<cmd>Neotree toggle<CR>", desc = "File [E]xplorer" },
  },
  opts = {
    close_if_last_window = true,
    filesystem = {
      follow_current_file = { enabled = true }, -- reveal the open file, like VS Code
      use_libuv_file_watcher = true,
      filtered_items = { hide_dotfiles = false, hide_gitignored = false },
    },
  },
}
