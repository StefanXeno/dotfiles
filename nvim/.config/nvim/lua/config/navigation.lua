-- Seamless Alt + h/j/k/l across Neovim splits, tmux panes and Hyprland windows.
--
-- Under Hyprland the key never reaches Neovim: Hyprland binds it to zsh/bin/hypr-nav, which asks
-- this Neovim over its RPC socket (DotfilesNavigate) to move to the split in that direction. Only
-- when there is none does hypr-nav move on to the tmux pane or the Hyprland window.
-- Without Hyprland (WSL, Docker) tmux sends Alt + h/j/k/l to Neovim (tmux/.tmux.conf), and the
-- mappings below move between splits or, at the edge, hand over to tmux.
local tmux_flag = { h = "-L", j = "-D", k = "-U", l = "-R" }

-- Move to the split in direction h/j/k/l; true if the cursor changed windows.
local function move(dir)
  local win = vim.api.nvim_get_current_win()
  vim.cmd("wincmd " .. dir)
  return vim.api.nvim_get_current_win() ~= win
end

-- Called by hypr-nav: nvim --server <socket> --remote-expr "v:lua.DotfilesNavigate('h')"
function _G.DotfilesNavigate(dir)
  return move(dir) and 1 or 0
end

for dir, flag in pairs(tmux_flag) do
  vim.keymap.set({ "n", "i", "v" }, "<M-" .. dir .. ">", function()
    if not move(dir) and vim.env.TMUX then
      vim.fn.system({ "tmux", "select-pane", flag })
    end
  end, { desc = "Go to the split / tmux pane " .. ({ h = "left", j = "below", k = "above", l = "right" })[dir] })
end
