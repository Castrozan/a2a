{ pkgs, identityPythonPaths }:
let
  pythonPath = pkgs.lib.concatStringsSep ":" (
    map (path: "${path}") ([ ./scripts ] ++ identityPythonPaths)
  );
in
pkgs.writeShellScriptBin "a2a" ''
  export PYTHONPATH=${pkgs.lib.escapeShellArg pythonPath}
  exec ${pkgs.python312}/bin/python3 -m a2a_cli "$@"
''
