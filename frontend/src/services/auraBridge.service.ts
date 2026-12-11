import { router } from '../app/router';

export interface NavigationDirective {
  action: 'navigate_screen' | 'open_module_form';
  screen?: string;
  module?: string;
  data?: Record<string, any>;
  reason?: string;
}

export class AuraBridgeService {
  private static instance: AuraBridgeService;

  public static getInstance(): AuraBridgeService {
    if (!AuraBridgeService.instance) {
      AuraBridgeService.instance = new AuraBridgeService();
    }
    return AuraBridgeService.instance;
  }

  /**
   * Navigates the application to the requested screen.
   */
  public navigateToScreen(screenPath: string): void {
    if (!screenPath) return;
    const normalized = screenPath.startsWith('/') ? screenPath : `/${screenPath}`;
    try {
      router.navigate(normalized);
    } catch (e) {
      console.warn('Navigation error via router, falling back to window.location:', e);
      window.location.hash = normalized;
    }
  }

  /**
   * Triggers an application module modal or form opening.
   */
  public openModuleForm(module: string, data?: Record<string, any>): void {
    window.dispatchEvent(
      new CustomEvent('senior-sathi-open-modal', {
        detail: { module, data },
      })
    );
  }

  /**
   * Broadcasts a cache invalidation / refresh event across active screens.
   */
  public notifyDataChanged(entityType: string, action: string = 'updated'): void {
    window.dispatchEvent(
      new CustomEvent('senior-sathi-refresh', {
        detail: { entityType, action, timestamp: Date.now() },
      })
    );
  }

  public subscribeToDataChanges(
    handler: (detail: { entityType: string; action: string; timestamp?: number }) => void
  ): () => void {
    const listener = (ev: Event) => {
      const customEv = ev as CustomEvent<{ entityType: string; action: string; timestamp?: number }>;
      if (customEv?.detail) {
        handler(customEv.detail);
      }
    };
    window.addEventListener('senior-sathi-refresh', listener);
    return () => window.removeEventListener('senior-sathi-refresh', listener);
  }

  /**
   * Parses attachment data for navigation or modal directives.
   */
  public handleAuraAttachments(attachments?: Array<{ type: string; id: string; name: string }>): void {
    if (!attachments || attachments.length === 0) return;

    for (const att of attachments) {
      if (att.type === 'navigation') {
        try {
          const navData: NavigationDirective = JSON.parse(att.name);
          if (navData.action === 'navigate_screen' && navData.screen) {
            this.navigateToScreen(navData.screen);
          } else if (navData.action === 'open_module_form' && navData.module) {
            this.openModuleForm(navData.module, navData.data);
          }
        } catch (e) {
          console.warn('Failed to parse navigation attachment:', e);
        }
      }
    }
  }
}

export const auraBridge = AuraBridgeService.getInstance();

