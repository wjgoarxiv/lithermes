-- LitHermes in WSL also puts this plugin into Tern for Windows, with a config.json that names the Hermes homes in WSL
-- (src/lib/ternWindows.js). Everywhere else there is no such file, and `homes` is nil.
local config: any = nil
pcall(function()
	config = tern.json.decode(tern.fs.read("config.json", 16384))
end)

local wsl = { homes = nil :: { string }? }
if type(config) == "table" and config.wsl == true and type(config.homes) == "table" then
	wsl.homes = config.homes
end

--- Whether this program is a shell of WSL.
function wsl.runs(program: string?): boolean
	return string.find(string.lower(program or ""), "wsl", 1, true) ~= nil
end

--- Whether the files can be looked at now. A look from Windows starts a WSL that sleeps, so a pane must run in it.
function wsl.awake(panes: { any }): boolean
	for _, info in if wsl.homes then panes else {} do
		if not info.exited and (wsl.runs(info.program) or string.sub(info.cwd or "", 1, 1) == "/") then
			return true
		end
	end
	return wsl.homes == nil
end

return wsl
