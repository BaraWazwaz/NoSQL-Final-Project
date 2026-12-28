"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Landscape } from "@/components/art";
import { Grid, PlaceCard, TourCard, TourGrid } from "@/components/cards";
import Icon from "@/components/icon";
import { useLanguage, useSession } from "@/components/providers";
import { Empty, Loaded, Splash } from "@/components/states";
import { Button, Section, TextLink, Wrap } from "@/components/ui";
import { useApi } from "@/util/hooks";
import { homeOf } from "@/util/roles";

export default function HomePage() {
  const { account } = useSession();
  const router = useRouter();
  const visitor = account.role === "VISITOR";
  useEffect(() => {
    if (!visitor) router.replace(homeOf(account.role));
  }, [visitor, account.role, router]);
  return visitor ? <VisitorHome account={account} /> : <Splash />;
}

function VisitorHome({ account }: { account?: any }) {
  const { t } = useLanguage();
  const [now] = useState(() => new Date().toISOString());
  const tours = useApi(`/tours?from_date=${now}`);
  useEffect(() => {
    document.title = t("Palestinian Heritage", "تراث فلسطين");
  }, [t]);
  return (
    <>
      <div className="relative">
        <Landscape className="absolute inset-0 size-full" />
        <Wrap className="relative min-h-[23rem] pt-10 pb-44 lg:min-h-[25rem] lg:pt-12">
          <h1 className="max-w-xl text-4xl leading-tight font-bold sm:text-5xl sm:leading-[1.15] rtl:leading-normal">
            {t("Explore heritage sites and tours", "اكتشف المواقع التراثية والجولات")}
          </h1>
          <SearchBox />
        </Wrap>
      </div>
      <div className="stitch" />
      <Wrap className="flex flex-col gap-14 py-10">
        <Section
          title={t("Upcoming tours", "الجولات القادمة")}
          actions={<TextLink href="/tours">{t("See all tours", "عرض كل الجولات")}</TextLink>}
        >
          <Loaded from={tours}>
            {(all) => {
              const open = all.filter((tour) => tour.status === "SCHEDULED").slice(0, 3);
              return open.length ? (
                <TourGrid>
                  {open.map((tour) => (
                    <TourCard key={tour.id} tour={tour} />
                  ))}
                </TourGrid>
              ) : (
                <Empty title={t("No upcoming tours yet", "لا توجد جولات قادمة بعد")} />
              );
            }}
          </Loaded>
        </Section>
        <ForYou interests={account.interests} />
      </Wrap>
    </>
  );
}

function SearchBox() {
  const { t } = useLanguage();
  const router = useRouter();
  const words = t("Search by name or idea", "ابحث بالاسم أو الفكرة");
  const button =
    "px-5 font-semibold text-white hover:bg-brand-dark focus-visible:-outline-offset-5 focus-visible:outline-white";
  return (
    <form
      role="search"
      className="mt-6 flex max-w-xl flex-wrap rounded-md border-[1.5px] border-ink bg-white focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-focus"
      onSubmit={(event) => {
        event.preventDefault();
        const text = String(new FormData(event.currentTarget).get("q") ?? "").trim();
        // Enter in the box counts as the first button: sites.
        const where = (event.nativeEvent as SubmitEvent).submitter?.getAttribute("value") ?? "/sites";
        router.push(text ? `${where}?q=${encodeURIComponent(text)}` : where);
      }}
    >
      <label className="flex min-w-48 flex-1 items-center gap-2.5 ps-3.5">
        <Icon name="search" className="size-5.5" />
        <input
          type="search"
          name="q"
          maxLength={200}
          aria-label={words}
          placeholder={t("Name or idea", "الاسم أو الفكرة")}
          className="h-13 w-full min-w-0 placeholder:text-soft focus:outline-none"
        />
      </label>
      <button type="submit" value="/sites" className={`${button} bg-brand`}>
        {t("Search sites", "ابحث في المواقع")}
      </button>
      <button type="submit" value="/guesthouses" className={`${button} rounded-e-[4px] bg-brand-dark`}>
        {t("Search guesthouses", "ابحث في بيوت الضيافة")}
      </button>
    </form>
  );
}

function ForYou({ interests }: { interests?: any }) {
  const { t } = useLanguage();
  const has = interests.length > 0;
  const sites = useApi(has ? "/sites/recommended" : null);
  const houses = useApi(has ? "/guesthouses/recommended" : null);
  const title = t("For you", "مقترحات لك");
  const edit = <TextLink href="/profile">{t("Change your interests", "غيّر اهتماماتك")}</TextLink>;

  if (!has) {
    return (
      <Section title={title}>
        <Empty title={t("Tell us what you like", "أخبرنا بما يعجبك")}>
          <p>{t("Add interests such as history or hiking to see places that suit you.", "أضف اهتمامات مثل التاريخ أو المشي لنقترح أماكن تناسبك.")}</p>
          <Button href="/profile">{t("Add interests", "أضف اهتماماتك")}</Button>
        </Empty>
      </Section>
    );
  }
  return (
    <Section title={title} actions={edit}>
      <Loaded from={sites}>
        {(siteList) => (
          <Loaded from={houses}>
            {(houseList) =>
              siteList.length + houseList.length ? (
                <Grid>
                  {siteList.slice(0, 4).map((place) => (
                    <PlaceCard key={place.id} place={place} base="/sites" />
                  ))}
                  {houseList.slice(0, 4).map((place) => (
                    <PlaceCard key={place.id} place={place} base="/guesthouses" />
                  ))}
                </Grid>
              ) : (
                <Empty title={t("Nothing matches your interests yet", "لا يوجد ما يناسب اهتماماتك بعد")} />
              )
            }
          </Loaded>
        )}
      </Loaded>
    </Section>
  );
}
