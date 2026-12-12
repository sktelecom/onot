// electron-builder afterSign hook: fail the build when the signed macOS app does not pass
// `codesign --verify --deep --strict`. It runs before the disk image is made or anything is
// uploaded, so a broken signature (#148) never reaches a release.
// CommonJS because electron-builder loads hooks with require().
const { execFileSync } = require("node:child_process");
const path = require("node:path");

exports.default = async function verifyMacosSignature(context) {
  if (context.electronPlatformName !== "darwin") return;
  const app = path.join(context.appOutDir, `${context.packager.appInfo.productFilename}.app`);
  try {
    execFileSync("codesign", ["--verify", "--deep", "--strict", "--verbose=2", app], {
      stdio: ["ignore", "inherit", "pipe"],
      encoding: "utf8",
    });
  } catch (error) {
    throw new Error(`codesign --verify failed for ${app}:\n${error.stderr ?? error.message}`);
  }
  console.log(`  • signature verified  app=${app}`);
};
