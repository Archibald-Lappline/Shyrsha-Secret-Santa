import React, { useEffect, useState } from 'react';
import { ExternalLink, Plus, Trash2 } from 'lucide-react';
import { AnimatePresence, motion } from 'motion/react';
import { useExchange } from '../context/ExchangeContext';
import { isValidSafeUrl } from '../utils/helpers';

export const WishlistTab: React.FC = () => {
  const {
    t,
    currentUser,
    activeGroup,
    myWishlist,
    addWishlistItem,
    removeWishlistItem,
    updateWishlistPrefs,
  } = useExchange();

  const wishlist = myWishlist;
  const readOnly = activeGroup?.status === 'closed';

  const [sizes, setSizes] = useState(wishlist?.sizes ?? '');
  const [doNotGive, setDoNotGive] = useState(wishlist?.doNotGive ?? '');
  const [itemName, setItemName] = useState('');
  const [itemComment, setItemComment] = useState('');
  const [itemLink, setItemLink] = useState('');
  const [linkError, setLinkError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setSizes(wishlist?.sizes ?? '');
    setDoNotGive(wishlist?.doNotGive ?? '');
  }, [activeGroup?.id, currentUser?.id, wishlist?.sizes, wishlist?.doNotGive]);

  if (!activeGroup || !currentUser || !wishlist) return null;

  const handleSavePrefs = (e: React.FormEvent) => {
    e.preventDefault();
    updateWishlistPrefs(sizes, doNotGive);
  };

  const handleAddItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!itemName.trim()) return;
    if (!isValidSafeUrl(itemLink)) {
      setLinkError(t('invalidUrl'));
      return;
    }
    setLinkError(null);
    setBusy(true);
    const res = await addWishlistItem({
      name: itemName.trim(),
      comment: itemComment.trim(),
      link: itemLink.trim(),
    });
    setBusy(false);
    if (!res.ok) return;
    setItemName('');
    setItemComment('');
    setItemLink('');
  };

  return (
    <div className="space-y-4 sm:space-y-6 stagger">
      <div className="bg-white border border-[#E3DFD6] rounded-2xl p-5 sm:p-8">
        <h1 className="font-display text-2xl font-semibold text-[#15221D]">
          {t('myWishlistTitle')}
        </h1>
        <p className="text-sm text-[#56635E] mt-1">{t('myWishlistSub')}</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 sm:gap-6 items-start">
        <div className="lg:col-span-7 space-y-4 sm:space-y-6">
          <section className="bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6 space-y-4">
            <h2 className="text-base font-semibold text-[#15221D]">
              {t('navWishlist')} ({wishlist.items.length})
            </h2>

            {wishlist.items.length === 0 ? (
              <p className="text-sm text-[#56635E] py-4">{t('emptyWishlist')}</p>
            ) : (
              <div className="divide-y divide-[#E3DFD6] border-t border-b border-[#E3DFD6]">
                <AnimatePresence initial={false}>
                {wishlist.items.map((item) => (
                  <motion.div
                    key={item.id}
                    layout
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    exit={{ opacity: 0, height: 0, x: 40 }}
                    transition={{ duration: 0.25 }}
                    className="overflow-hidden"
                  >
                  <div className="py-4 flex items-start justify-between gap-3 sm:gap-4">
                    <div className="space-y-1 min-w-0">
                      <p className="text-sm font-semibold text-[#15221D] break-words">
                        {item.name}
                      </p>
                      {item.comment && (
                        <p className="text-xs text-[#56635E] leading-relaxed">
                          {item.comment}
                        </p>
                      )}
                      {item.link && (
                        <a
                          href={item.link}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 min-h-[32px] text-xs font-medium text-[#11342A] hover:underline"
                        >
                          <span>{t('openLink')}</span>
                          <ExternalLink className="w-3.5 h-3.5" />
                        </a>
                      )}
                    </div>

                    {!readOnly && (
                    <button
                      type="button"
                      onClick={() => removeWishlistItem(item.id)}
                      className="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-xl text-[#56635E] hover:text-[#A81E2B] hover:bg-[#F7F5F0] transition-colors cursor-pointer shrink-0"
                      aria-label={t('removeItem')}
                      title={t('removeItem')}
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                    )}
                  </div>
                  </motion.div>
                ))}
                </AnimatePresence>
              </div>
            )}

            {readOnly ? (
              <p className="pt-2 text-xs text-[#56635E]">{t('groupClosedNote')}</p>
            ) : (
            <form onSubmit={handleAddItem} className="pt-2 space-y-4">
              <h3 className="text-sm font-semibold text-[#15221D]">
                {t('addItemTitle')}
              </h3>

              <div>
                <label className="block text-xs font-medium text-[#56635E] mb-1.5">
                  {t('itemNameLabel')}
                </label>
                <input
                  type="text"
                  required
                  value={itemName}
                  onChange={(e) => setItemName(e.target.value)}
                  placeholder={t('itemNamePlaceholder')}
                  className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm focus:outline-none focus:ring-2 focus:ring-[#11342A]"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-[#56635E] mb-1.5">
                  {t('itemCommentLabel')}
                </label>
                <textarea
                  rows={2}
                  value={itemComment}
                  onChange={(e) => setItemComment(e.target.value)}
                  placeholder={t('itemCommentPlaceholder')}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm focus:outline-none focus:ring-2 focus:ring-[#11342A]"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-[#56635E] mb-1.5">
                  {t('itemLinkLabel')}
                </label>
                <input
                  type="url"
                  inputMode="url"
                  autoCapitalize="off"
                  autoCorrect="off"
                  value={itemLink}
                  onChange={(e) => {
                    setItemLink(e.target.value);
                    setLinkError(null);
                  }}
                  placeholder={t('itemLinkPlaceholder')}
                  className="w-full min-h-[44px] px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-[#11342A]"
                />
                {linkError && (
                  <p className="text-xs text-[#A81E2B] mt-1">{linkError}</p>
                )}
              </div>

              <button
                type="submit"
                disabled={busy}
                className="w-full sm:w-auto justify-center disabled:opacity-50 min-h-[48px] sm:min-h-[44px] px-5 py-2.5 rounded-xl bg-[#11342A] hover:bg-[#1B4B3D] text-white text-sm font-semibold inline-flex items-center gap-2 transition active:scale-[0.98] cursor-pointer"
              >
                <Plus className="w-4 h-4" />
                <span>{t('addItemBtn')}</span>
              </button>
            </form>
            )}
          </section>
        </div>

        <div className="lg:col-span-5">
          <form
            onSubmit={handleSavePrefs}
            className="bg-white border border-[#E3DFD6] rounded-2xl p-4 sm:p-6"
          >
            <fieldset disabled={readOnly} className="space-y-4 disabled:opacity-70">
            <div>
              <label className="block text-sm font-semibold text-[#15221D] mb-1.5">
                {t('sizesLabel')}
              </label>
              <textarea
                rows={3}
                value={sizes}
                onChange={(e) => setSizes(e.target.value)}
                placeholder="Clothing M, Shoe EU 39, Ring 17..."
                className="w-full px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm focus:outline-none focus:ring-2 focus:ring-[#11342A]"
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-[#A81E2B] mb-1.5">
                {t('doNotGiveLabel')}
              </label>
              <textarea
                rows={3}
                value={doNotGive}
                onChange={(e) => setDoNotGive(e.target.value)}
                placeholder="Allergies, scents, items you already own..."
                className="w-full px-3.5 py-2.5 rounded-xl border border-[#E3DFD6] bg-[#F7F5F0]/40 text-sm focus:outline-none focus:ring-2 focus:ring-[#11342A]"
              />
            </div>

            <button
              type="submit"
              className="w-full min-h-[48px] sm:min-h-[44px] px-5 py-2.5 rounded-xl bg-[#A81E2B] hover:bg-[#8E1722] text-white text-sm font-semibold transition active:scale-[0.98] cursor-pointer"
            >
              {t('savePrefsBtn')}
            </button>
          </fieldset>
          </form>
        </div>
      </div>
    </div>
  );
};
