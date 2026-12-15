import type { PromoBannerContent } from "@/components/ui/PromoBanner";

/*
  Промо-контент главной. Акций в API пока нет, поэтому баннеры ведут на настоящие
  рубрики и сортировки каталога; цены по фильтру требуют валюту, иначе бэк ответит 422.
*/

export const HERO_BANNER: PromoBannerContent = {
  eyebrow: "Объявления по всей Молдове",
  title: "Найдётся всё, что нужно",
  description: "Машины, квартиры и техника от частных продавцов — напрямую, без посредников.",
  href: "/categories",
  actionLabel: "Смотреть рубрики",
  tone: "slate",
  iconSlug: "electronics",
};

export const SIDE_BANNERS: PromoBannerContent[] = [
  {
    eyebrow: "Подборка недели",
    title: "Дома и квартиры",
    description: "Свой угол в городе и за городом.",
    href: "/categories/real-estate",
    actionLabel: "Выбрать жильё",
    tone: "lilac",
    iconSlug: "real-estate",
  },
  {
    eyebrow: "Выгодно",
    title: "Телефоны: от доступных к флагманам",
    description: "Сначала самые недорогие в леях.",
    href: "/categories/phones?sort=price_asc&currency=MDL",
    actionLabel: "Смотреть",
    tone: "deep",
    iconSlug: "phones",
  },
];

export const BENEFITS = [
  {
    title: "Напрямую с продавцом",
    description: "Никаких посредников и скрытых комиссий: договариваетесь сами.",
  },
  {
    title: "Удобные фильтры",
    description: "Цена, район и характеристики — найдите нужное за пару кликов.",
  },
  {
    title: "Как приложение",
    description: "Добавьте сайт на главный экран телефона и открывайте в одно касание.",
  },
];
