-- VS Code-like look: status bar at the bottom, buffer tabs at the top, indentation guides
return {
  -- File type icons (needs a Nerd Font in the terminal)
  { "nvim-tree/nvim-web-devicons", lazy = true },

  { -- Status bar: mode, git branch and diff, diagnostics, file path, file type, position
    "nvim-lualine/lualine.nvim",
    dependencies = { "nvim-tree/nvim-web-devicons" },
    opts = {
      options = {
        theme = "dracula",
        globalstatus = true, -- one status bar for all splits, like VS Code
        disabled_filetypes = { statusline = { "neo-tree" } },
      },
      sections = {
        lualine_a = { "mode" },
        lualine_b = { "branch", "diff", "diagnostics" },
        lualine_c = { { "filename", path = 1 } },
        lualine_x = { "encoding", "fileformat", "filetype" },
        lualine_y = { "progress" },
        lualine_z = { "location" },
      },
    },
  },

  { -- Open buffers as tabs at the top
    "akinsho/bufferline.nvim",
    version = "*",
    dependencies = { "nvim-tree/nvim-web-devicons" },
    event = "VeryLazy",
    opts = {
      options = {
        diagnostics = "nvim_lsp",
        show_buffer_close_icons = true,
        always_show_bufferline = true,
        -- Leave room for the file explorer instead of drawing tabs above it
        offsets = { { filetype = "neo-tree", text = "Explorer", highlight = "Directory", separator = true } },
      },
    },
  },

  { -- Indentation guides on every level
    "lukas-reineke/indent-blankline.nvim",
    main = "ibl",
    event = { "BufReadPost", "BufNewFile" },
    opts = {
      indent = { char = "│", tab_char = "│" },
      scope = { enabled = false }, -- mini.indentscope highlights the current scope
      exclude = { filetypes = { "help", "neo-tree", "lazy", "mason", "notify" } },
    },
  },

  { -- Highlight the indentation of the block under the cursor
    "echasnovski/mini.indentscope",
    event = { "BufReadPost", "BufNewFile" },
    opts = { symbol = "│", options = { try_as_border = true } },
    init = function()
      vim.api.nvim_create_autocmd("FileType", {
        pattern = { "help", "neo-tree", "lazy", "mason", "notify" },
        callback = function()
          vim.b.miniindentscope_disable = true
        end,
      })
    end,
  },
}
