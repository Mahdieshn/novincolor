export type HomeSectionKey = 'hero' | 'benefits' | 'categories' | 'featured' | 'bestsellers' | 'collections' | 'routine' | 'brands' | 'journal' | 'faq' | 'consultation'

export interface HomeStep {
  id: number
  title: string
  description: string
  link_url: string
}

export interface HomeItem {
  id: number
  title: string
  accent: string
  eyebrow: string
  description: string
  badge: string
  caption: string
  note: string
  link_label: string
  link_url: string
  image: string | null
  mobile_image: string | null
  image_alt: string
  icon: string
  steps: HomeStep[]
}

export interface HomeSection {
  key: HomeSectionKey
  eyebrow: string
  title: string
  description: string
  link_label: string
  link_url: string
  secondary_link_label: string
  secondary_link_url: string
  note: string
  caption: string
  items: HomeItem[]
}

export interface HomePageContent {
  seo_title: string
  seo_description: string
  sections: HomeSection[]
}
