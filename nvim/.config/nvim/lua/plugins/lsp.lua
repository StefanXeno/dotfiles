-- Language servers (VS Code: IntelliSense, go to definition, rename, quick fix).
-- mason installs the servers on first start into ~/.local/share/nvim/mason; servers that need npm
-- or go are only installed where that tool exists (node comes from mise).
local function needs(tool, list)
  return vim.fn.executable(tool) == 1 and list or {}
end

return {
  "neovim/nvim-lspconfig",
  event = { "BufReadPre", "BufNewFile" },
  dependencies = {
    { "williamboman/mason.nvim", opts = {} },
    "williamboman/mason-lspconfig.nvim",
    "WhoIsSethDaniel/mason-tool-installer.nvim",
    { "j-hui/fidget.nvim", opts = {} }, -- LSP progress in the corner
    "hrsh7th/cmp-nvim-lsp",
  },
  config = function()
    vim.api.nvim_create_autocmd("LspAttach", {
      group = vim.api.nvim_create_augroup("lsp-attach", { clear = true }),
      callback = function(event)
        local builtin = require("telescope.builtin")
        local function map(keys, func, desc, opts)
          opts = vim.tbl_extend("force", { buffer = event.buf, desc = "LSP: " .. desc }, opts or {})
          vim.keymap.set("n", keys, func, opts)
        end
        map("gd", builtin.lsp_definitions, "[G]oto [D]efinition")
        map("gr", builtin.lsp_references, "[G]oto [R]eferences", { nowait = true })
        map("gI", builtin.lsp_implementations, "[G]oto [I]mplementation")
        map("gD", vim.lsp.buf.declaration, "[G]oto [D]eclaration")
        map("<leader>D", builtin.lsp_type_definitions, "Type [D]efinition")
        map("<leader>ds", builtin.lsp_document_symbols, "[D]ocument [S]ymbols")
        map("<leader>ws", builtin.lsp_dynamic_workspace_symbols, "[W]orkspace [S]ymbols")
        map("<leader>rn", vim.lsp.buf.rename, "[R]e[n]ame")
        map("<leader>ca", vim.lsp.buf.code_action, "[C]ode [A]ction")
        map("K", vim.lsp.buf.hover, "Hover Documentation")

        -- Highlight other uses of the word under the cursor
        local client = vim.lsp.get_client_by_id(event.data.client_id)
        if client and client:supports_method("textDocument/documentHighlight") then
          vim.api.nvim_create_autocmd({ "CursorHold", "CursorHoldI" }, {
            buffer = event.buf,
            callback = vim.lsp.buf.document_highlight,
          })
          vim.api.nvim_create_autocmd({ "CursorMoved", "CursorMovedI" }, {
            buffer = event.buf,
            callback = vim.lsp.buf.clear_references,
          })
        end
      end,
    })

    vim.lsp.config("*", { capabilities = require("cmp_nvim_lsp").default_capabilities() })
    vim.lsp.config("lua_ls", {
      settings = {
        Lua = {
          runtime = { version = "LuaJIT" },
          workspace = { checkThirdParty = false, library = vim.api.nvim_get_runtime_file("", true) },
          diagnostics = { globals = { "vim" } },
        },
      },
    })
    vim.lsp.config("marksman", { cmd_env = { DOTNET_SYSTEM_GLOBALIZATION_INVARIANT = "1" } })

    local servers = { "lua_ls", "marksman", "terraformls" }
    vim.list_extend(
      servers,
      needs("npm", {
        "bashls", -- uses shellcheck from mise for diagnostics
        "yamlls",
        "jsonls",
        "dockerls",
        "docker_compose_language_service",
        "pyright",
        "ts_ls",
      })
    )
    vim.list_extend(servers, needs("go", { "gopls" }))

    require("mason-lspconfig").setup({
      -- vim.lsp.enable() every installed server; stylua is only used as a formatter (conform)
      automatic_enable = { exclude = { "stylua" } },
    })
    -- Installs the servers too (unlike mason-lspconfig it also works headless, for a first setup)
    require("mason-tool-installer").setup({ ensure_installed = vim.list_extend(servers, { "stylua" }) })
  end,
}
