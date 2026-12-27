{ pkgs, identityPythonPaths }:
let
  python = pkgs.python312;
  compiledPythonSources =
    sourcePath:
    pkgs.runCommand (baseNameOf sourcePath) { nativeBuildInputs = [ python ]; } ''
      cp -r ${sourcePath} $out
      chmod -R u+w $out
      python3 -m compileall -q $out
    '';
  pythonPath = pkgs.lib.concatStringsSep ":" (
    map (pkgs.liveCheckoutPath or (path: "${compiledPythonSources path}")) (
      [ ./scripts ] ++ identityPythonPaths
    )
  );
in
pkgs.writeShellScriptBin "a2a" ''
  export PYTHONPATH=${pkgs.lib.escapeShellArg pythonPath}
  exec ${python}/bin/python3 -m a2a_cli "$@"
''
