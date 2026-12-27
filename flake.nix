{
  description = "OpenLoupe — static colors for the Loupedeck Live S";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "aarch64-darwin" "x86_64-darwin" ];
      forAllSystems = nixpkgs.lib.genAttrs systems;
    in {
      packages = forAllSystems (system:
        let
          pkgs = import nixpkgs { inherit system; };
          py = pkgs.python3Packages;
        in {
          default = py.buildPythonApplication {
            pname = "openloupe";
            version = "0.1.0";
            src = self;
            pyproject = true;
            build-system = [ py.hatchling ];
            dependencies = [ py.pyside6 py.platformdirs py.pyserial ]
              ++ pkgs.lib.optionals pkgs.stdenv.isLinux [ py.jeepney ];
            nativeBuildInputs = [ pkgs.qt6.wrapQtAppsHook ];
            buildInputs = [ pkgs.qt6.qtbase pkgs.qt6.qtsvg ]
              ++ pkgs.lib.optionals pkgs.stdenv.isLinux [ pkgs.qt6.qtwayland ];
            dontWrapQtApps = true;
            preFixup = ''
              makeWrapperArgs+=( "''${qtWrapperArgs[@]}" )
            '';
            nativeCheckInputs = [ py.pytestCheckHook ];
            env.QT_QPA_PLATFORM = "offscreen";
            pythonImportsCheck = [ "openloupe" ];
            meta = {
              description = "Static touch-key colors for the Loupedeck Live S";
              license = pkgs.lib.licenses.mit;
              mainProgram = "openloupe";
              platforms = systems;
            };
          };
        });

      apps = forAllSystems (system: {
        default = {
          type = "app";
          program = "${self.packages.${system}.default}/bin/openloupe";
        };
      });

      devShells = forAllSystems (system:
        let
          pkgs = import nixpkgs { inherit system; };
          python = pkgs.python3.withPackages (py: [
            py.pyside6 py.platformdirs py.pyserial py.pytest
          ] ++ pkgs.lib.optionals pkgs.stdenv.isLinux [ py.jeepney ]);
          qtPackages = [ pkgs.qt6.qtbase pkgs.qt6.qtsvg ]
            ++ pkgs.lib.optionals pkgs.stdenv.isLinux [ pkgs.qt6.qtwayland ];
        in {
          default = pkgs.mkShell {
            packages = [ python pkgs.ruff ];
            QT_PLUGIN_PATH = pkgs.lib.makeSearchPath pkgs.qt6.qtbase.qtPluginPrefix qtPackages;
            shellHook = ''
              export PYTHONPATH="$PWD/src''${PYTHONPATH:+:$PYTHONPATH}"
            '';
          };
        });

      nixosModules.default = { ... }: {
        services.udev.extraRules = ''
          SUBSYSTEM=="tty", ATTRS{idVendor}=="2ec2", ATTRS{idProduct}=="0006", GROUP="dialout", MODE="0660", TAG+="uaccess"
        '';
      };
    };
}
