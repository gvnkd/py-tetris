{
  description = "Tetris game written in Python (pygame)";

  inputs = {
    # stable: fewer surprise rebuilds; flake.lock pins the exact revision
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";
  };

  outputs = { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];

      # keep in sync with src/py_tetris/__init__.py (__version__), the single
      # source of truth for the Python package (pyproject reads it dynamically)
      version = "1.2.0";

      # one hermetic check derivation: a python env with `env` packages runs
      # `cmds` as the checkPhase (no build/configure/make, empty $out)
      mkPyCheck =
        pkgs:
        name:
        env:
        cmds:
        pkgs.stdenv.mkDerivation {
          pname = "py-tetris-${name}";
          inherit version;
          src = self;
          nativeBuildInputs = [ (pkgs.python3.withPackages env) ];
          dontConfigure = true;
          dontMake = true;
          dontBuild = true;
          doCheck = true;
          installPhase = "mkdir -p $out";
          checkPhase = ''
            runHook preCheck
            ${cmds}
            runHook postCheck
          '';
        };

      forAllSystems = f: nixpkgs.lib.genAttrs systems (system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          pyTetris = pkgs.python3Packages.buildPythonApplication {
            pname = "py-tetris";
            inherit version;
            src = self;
            pyproject = true;
            build-system = [ pkgs.python3Packages.setuptools ];
            dependencies = [ pkgs.python3Packages.pygame ];
            # pyproject depends on "pygame" (upstream dist name), matching
            # nixpkgs 26.05's python3Packages.pygame, so the wheel's
            # Requires-Dist passes pythonRuntimeDepsCheck. If the flake is
            # ever switched to nixos-unstable (where pygame is pygame-ce,
            # dist name "pygame-ce"), that check fails again: either flip the
            # pyproject dep to pygame-ce or re-add dontCheckRuntimeDeps.
            # the test suite runs in checks, not during the build
            doInstallCheck = false;
            postInstall = ''
              install -Dm644 $src/py-tetris.desktop \
                $out/share/applications/py-tetris.desktop
              install -Dm644 $src/icons/py-tetris-128.png \
                $out/share/icons/hicolor/128x128/apps/py-tetris.png
              install -Dm644 $src/icons/py-tetris-512.png \
                $out/share/icons/hicolor/512x512/apps/py-tetris.png
            '';
            meta = {
              description = "Tetris game written in Python";
              mainProgram = "py-tetris";
              desktopName = "py-tetris.desktop";
              license = pkgs.lib.licenses.mit;
            };
          };
        in
        f pkgs pyTetris
      );
    in
    {
      packages = forAllSystems (_: pyTetris: { default = pyTetris; });

      # `nix fmt` support: ruff needs its `format` subcommand, so wrap it
      formatter = nixpkgs.lib.genAttrs systems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
        in
        pkgs.writeShellScriptBin "fmt" ''
          exec ${pkgs.python3Packages.ruff}/bin/ruff format "$@"
        ''
      );

      apps = forAllSystems (_: pyTetris: {
        default = {
          type = "app";
          program = "${pyTetris}/bin/py-tetris";
        };
      });

      devShells = forAllSystems (pkgs: _pyTetris: {
        default = pkgs.mkShell {
          packages = [
            pkgs.python3
            pkgs.python3Packages.pygame
            pkgs.python3Packages.pytest
            pkgs.python3Packages.pytest-cov
            pkgs.python3Packages.mypy
            pkgs.python3Packages.ruff
            # pre-commit lives at the top level in nixpkgs 26.05
            # (python3Packages.pre-commit does not exist)
            pkgs.pre-commit
          ];
          # NB: no dollar-brace parameter expansion in this string — Nix
          # interpolates dollar-brace groups in strings and would mangle the
          # shell code. Use bare $VAR, $(...), and if/else instead.
          # Find the repo root by walking up to the flake.nix marker, so the
          # hook works even when the shell is entered from a subdirectory.
          shellHook = ''
            root="$(pwd)"
            while [ "$root" != "/" ] && [ ! -f "$root/flake.nix" ]; do
              root="$(dirname "$root")"
            done
            if [ -n "$PYTHONPATH" ]; then
              export PYTHONPATH="$root/src:$PYTHONPATH"
            else
              export PYTHONPATH="$root/src"
            fi
            echo "Run the game with: python3 -m py_tetris  (or: nix run .#)"
            echo "Run the tests with: python3 -m pytest tests -v"
            echo "Type-check with:   python3 -m mypy"
            echo "Lint & format:     ruff check . && ruff format ."
            echo "Commit hooks:      pre-commit install (or: nix fmt)"
          '';
        };
      });

      checks = forAllSystems (pkgs: _pyTetris: {
        default = mkPyCheck pkgs "tests" (ps: with ps; [ pytest pytest-cov pygame ]) ''
          PYTHONPATH=src python -m pytest tests -v --cov --cov-report=term-missing
        '';
        mypy = mkPyCheck pkgs "mypy" (ps: with ps; [ mypy pygame pytest ]) ''
          python -m mypy
        '';
        ruff = mkPyCheck pkgs "ruff" (ps: [ ps.ruff ]) ''
          ruff check .
          ruff format --check .
        '';
      });
    };
}