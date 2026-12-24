import { apiClient, resourceApi, type Schema } from '@/api';

export type ProductListItem = Schema<'ProductListItem'>;
export type ProductRead = Schema<'ProductRead'>;
export type ProductKind = Schema<'ProductKind'>;
export type Tracking = Schema<'Tracking'>;
export type SpecificationRead = Schema<'SpecificationRead'>;
export type SpecificationWrite = Schema<'SpecificationWrite'>;
export type CategoryRead = Schema<'ProductCategoryRead'>;
export type ManufacturerRead = Schema<'ManufacturerRead'>;
export type UnitRead = Schema<'UnitRead'>;

/** The product catalogue (D-161). Used only through this feature's hooks (Rule §8). */
export const productsApi = {
  ...resourceApi<ProductListItem, ProductRead, Schema<'ProductCreate'>, Schema<'ProductUpdate'>>(
    '/products',
  ),
  /** Exactly what the scanner read; `404` when no product has it. */
  async byBarcode(code: string, signal?: AbortSignal): Promise<ProductRead> {
    const config = { params: { code }, signal };
    const { data } = await apiClient.get<ProductRead>('/products/by-barcode', config);
    return data;
  },
};

export const categoriesApi = resourceApi<
  CategoryRead,
  CategoryRead,
  Schema<'ProductCategoryCreate'>,
  Schema<'ProductCategoryUpdate'>
>('/product-categories');

export const manufacturersApi = resourceApi<
  ManufacturerRead,
  ManufacturerRead,
  Schema<'ManufacturerCreate'>,
  Schema<'ManufacturerUpdate'>
>('/manufacturers');

export const unitsApi = resourceApi<UnitRead, UnitRead, Schema<'UnitCreate'>, Schema<'UnitUpdate'>>(
  '/units-of-measure',
);
