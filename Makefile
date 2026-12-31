MODEL := model/NREP_Tariff_LCOE_Model.xlsx

.PHONY: data images simulate model deck site check all

data:
	uv run python -m nrep.fetch

# Sentinel-2 plant views and Commons photos for the case page; credits land in data/images.csv.
images:
	uv run python -m nrep.fetch images

# Seeded draws behind the Uncertainty tab. Rerun after any input changes, then rebuild the model.
simulate:
	uv run python -m nrep.simulate

# openpyxl writes formulas only; LibreOffice recalculates so the saved file carries values.
model:
	uv run python -m nrep.build_model
	mkdir -p build
	soffice --headless --calc --convert-to xlsx --outdir build $(MODEL) >/dev/null
	mv build/$(notdir $(MODEL)) $(MODEL)

# build_map draws docs/map.png and docs/waterfall.png; both read the recalculated workbook.
deck:
	uv run python -m nrep.build_map
	uv run python -m nrep.build_deck
	soffice --headless --convert-to pdf --outdir deck deck/NREP_Tariff_Replicability.pptx >/dev/null
	soffice --headless --convert-to pdf --outdir onepager onepager/NREP_onepager.pptx >/dev/null

# The web case page reads JSON exported from the recalculated workbook; Vercel builds web/ only.
site:
	uv run python -m nrep.export_site
	npm --prefix web ci
	npm --prefix web test
	npm --prefix web run build

check:
	uv run ruff check src tests
	uv run pytest -q

all: model deck check
