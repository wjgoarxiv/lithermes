-- The half beside the shells, with work only in Tern for Windows. Each shell gets its pane's number from Tern, but WSL
-- passes on only what WSLENV names, and without the number the goal card of a chat writes no file.
local wsl = require("./wsl")

if wsl.homes then
	tern.on("spawn", function(spec: any): any
		local names = spec.env.WSLENV or tern.getenv("WSLENV") or ""
		if not wsl.runs(spec.program) or string.find(`:{names}:`, ":TERN_PANE[:/]") then
			return nil
		end
		spec.env.WSLENV = if names == "" then "TERN_PANE/u" else `TERN_PANE/u:{names}`
		return spec
	end)
end
