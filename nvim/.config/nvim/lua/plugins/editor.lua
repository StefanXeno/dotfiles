-- Editing helpers: formatting on save, git signs, auto pairs, key hints.
-- Commenting needs no plugin: gcc / gc{motion} are built into Neovim.
return {
  { -- Format on save; falls back to the language server where no formatter is set
    "stevearc/conform.nvim",
    event = "BufWritePre",
    opts = {
      notify_on_error = false,
      format_on_save = { timeout_ms = 500, lsp_format = "fallback" },
      formatters_by_ft = {
        lua = { "stylua" }, -- installed by mason, reads .editorconfig
        sh = { "shfmt" }, -- from mise, reads .editorconfig
        bash = { "shfmt" },
      },
    },
  },

  { -- Git changes in the gutter
    "lewis6991/gitsigns.nvim",
    event = { "BufReadPre", "BufNewFile" },
    opts = {
      signs = {
        add = { text = "+" },
        change = { text = "~" },
        delete = { text = "_" },
        topdelete = { text = "‾" },
        changedelete = { text = "~" },
      },
    },
  },

  { -- Close brackets and quotes automatically
    "windwp/nvim-autopairs",
    event = "InsertEnter",
    dependencies = { "hrsh7th/nvim-cmp" },
    config = function()
      require("nvim-autopairs").setup({})
      -- Add the parentheses after accepting a function in the completion popup
      require("cmp").event:on("confirm_done", require("nvim-autopairs.completion.cmp").on_confirm_done())
    end,
  },

  { -- Shows the possible keys after <Space> (or any other prefix)
    "folke/which-key.nvim",
    event = "VeryLazy",
    opts = {
      notify = false,
      spec = {
        { "<leader>b", group = "[B]uffer" },
        { "<leader>c", group = "[C]ode" },
        { "<leader>d", group = "[D]ocument" },
        { "<leader>r", group = "[R]ename" },
        { "<leader>s", group = "[S]earch" },
        { "<leader>w", group = "[W]orkspace" },
      },
    },
  },
}
