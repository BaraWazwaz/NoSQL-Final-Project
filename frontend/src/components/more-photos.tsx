import Photo from "./photo";

/** The gallery after the first photo, which is already at the top of the page. */
export default function MorePhotos({ photos, id }: { photos?: any; id?: any }) {
  if (photos.length < 2) return null;
  return (
    <ul className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3">
      {photos.slice(1).map((photo) => (
        <li key={photo.url}>
          <Photo photo={photo} id={id} className="aspect-3/2 w-full rounded-md" />
        </li>
      ))}
    </ul>
  );
}
