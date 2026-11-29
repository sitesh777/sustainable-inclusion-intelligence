import sortConfig from "./country-sort-fields.json";

export const COUNTRY_SORT_FIELDS = sortConfig.fields;
export const DEFAULT_COUNTRY_SORT = sortConfig.default;
export type CountrySortField = (typeof COUNTRY_SORT_FIELDS)[number];

export function countrySortParam(field: CountrySortField): string {
  return field;
}
