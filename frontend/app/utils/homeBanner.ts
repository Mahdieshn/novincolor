const banners = {
  '/media/homepage/initial/hero-car-banner.webp': 'hero-car',
  '/media/homepage/initial/care-essentials-banner.webp': 'care-essentials',
  '/media/homepage/initial/care-essentials-banner-desktop-v2.webp': 'care-essentials',
  '/media/homepage/initial/hero-paint-banner.webp': 'hero-paint',
  '/media/homepage/initial/collection-polish-banner.webp': 'collection-polish',
  '/media/homepage/initial/collection-polish-banner-desktop-v2.webp': 'collection-polish',
  '/media/homepage/initial/collection-microfiber-banner.webp': 'collection-microfiber',
} as const

export function getHomeBannerMobile(image: string | null) {
  const name = banners[image as keyof typeof banners]
  return name ? `/images/homepage/${name}-mobile-v1.webp` : undefined
}
