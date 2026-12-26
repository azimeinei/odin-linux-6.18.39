// SPDX-License-Identifier: GPL-2.0-only
/*
 * Temporary notifier bridge for the Odin charger port.
 *
 * The Venus source tree carries mi_disp_notifier.h and downstream display
 * users, but its techpack display implementation is not part of the top-level
 * 6.18 Kbuild. Keep the charger linkable until a real display owner is ported.
 * These weak no-op symbols are intentionally superseded by a strong display
 * implementation when one is linked.
 */

#include <linux/notifier.h>
#include <drm/mi_disp_notifier.h>

int __weak mi_disp_register_client(struct notifier_block *nb)
{
	return 0;
}
EXPORT_SYMBOL_GPL(mi_disp_register_client);

int __weak mi_disp_unregister_client(struct notifier_block *nb)
{
	return 0;
}
EXPORT_SYMBOL_GPL(mi_disp_unregister_client);

int __weak mi_disp_notifier_call_chain(unsigned long val, void *v)
{
	return NOTIFY_DONE;
}
EXPORT_SYMBOL_GPL(mi_disp_notifier_call_chain);
