import { useEffect, useState } from "react";
import { Button, Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@openreel/ui";
import { version as webVersion } from "../../../package.json";

const desktopVersion = webVersion;      // ClipKontrast Studio has no separate desktop build
import { DOCS_URL, ISSUES_URL } from "./about-links";
import { useT } from "@openreel/i18n/react";

export { DOCS_URL, ISSUES_URL };
const LICENSE_URL = "https://github.com/Augani/openreel-video/blob/main/LICENSE";

function runtimeLabel(): string {
  return typeof window !== "undefined" && window.openreel?.platform === "desktop" ? "Desktop app" : "Browser";
}

interface AboutDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

/** Version, licence and where to find help. */
export function AboutDialog({ open, onOpenChange }: AboutDialogProps) {
  const desktop = window.openreel?.platform === "desktop";
  const [nativeVersion, setNativeVersion] = useState(desktopVersion);
  useEffect(() => {
    if (!open || !desktop) return;
    let active = true;
    window.openreel?.mcp?.getAppInfo?.().then(info => {
      if (active && info.appVersion) setNativeVersion(info.appVersion);
    }).catch(() => {});
    return () => { active = false; };
  }, [desktop, open]);
  const t = useT();
  const link = (href: string, label: string) => (
    <Button asChild variant="outline" size="sm">
      <a href={href} target="_blank" rel="noopener noreferrer">
        {label}
      </a>
    </Button>
  );
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-sm" data-testid="about-dialog">
        <DialogHeader>
          <DialogTitle>{t("About ClipKontrast Studio")}</DialogTitle>
          <DialogDescription>{t("The video editor in ClipKontrast. Built on OpenReel Video, the open source editor by Augustus Otu and contributors.")}</DialogDescription>
        </DialogHeader>
        <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-1.5 text-[12px]">
          <dt className="text-fg-muted">{t("Version")}</dt>
          <dd className="text-fg" data-testid="about-version">{desktop ? nativeVersion : webVersion}</dd>
          <dt className="text-fg-muted">{t("Running as")}</dt>
          <dd className="text-fg">{t(runtimeLabel())}</dd>
          <dt className="text-fg-muted">{t("Licence")}</dt>
          <dd className="text-fg">
            <a className="underline decoration-fg-muted underline-offset-2 hover:text-accent" href={LICENSE_URL} target="_blank" rel="noopener noreferrer">
              MIT (OpenReel Video)
            </a>
          </dd>
        </dl>
        <div className="flex flex-wrap gap-2 pt-1">
          {link("https://clipkontrast.com/report", "Report a problem")}
          {link("https://github.com/Augani/openreel-video", "OpenReel Video")}
        </div>
      </DialogContent>
    </Dialog>
  );
}
