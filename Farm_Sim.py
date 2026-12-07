"""A tractor-centered farming game with timed field implements."""

import math
import os

import pygame


WIDTH = 1280
HEIGHT = 720
BACKGROUND_FILE = "farm background.png"

PLOW_DURATION_MS = 30 * 1000
PLANT_DURATION_MS = 30 * 1000
FERTILIZE_DURATION_MS = 30 * 1000

TOOL_PLOW = "Plow"
TOOL_PLANTER = "Planter"
TOOL_SPREADER = "Spreader"
TOOLS = (TOOL_PLOW, TOOL_PLANTER, TOOL_SPREADER)


class Crop:
    def __init__(
        self,
        name: str,
        seed_cost: int,
        sell_price: int,
        sprite_prefix: str,
        regrows_after_harvest: bool = False,
    ) -> None:
        self.name = name
        self.seed_cost = seed_cost
        self.sell_price = sell_price
        self.sprite_prefix = sprite_prefix
        self.regrows_after_harvest = regrows_after_harvest


class PlotTile:
    def __init__(
        self,
        rect: pygame.Rect,
        crop: Crop | None = None,
        growth: int = 0,
        soil_phase: str = "bare",
        fertilized: bool = False,
    ) -> None:
        self.rect = rect
        self.crop = crop
        self.growth = growth
        self.soil_phase = soil_phase
        self.fertilized = fertilized


CROPS = (
    Crop("Wheat", 4, 12, "wheet"),
    Crop("Corn", 6, 18, "corn"),
    Crop("Grass", 2, 8, "grass", True),
)


class FarmGame:
    def __init__(self, background_path: str) -> None:
        self.background = pygame.image.load(background_path).convert()
        self.background = pygame.transform.smoothscale(
            self.background, (WIDTH, HEIGHT)
        )
        self.font = pygame.font.SysFont("arial", 20, bold=True)
        self.small_font = pygame.font.SysFont("arial", 15)
        self.title_font = pygame.font.SysFont("arial", 26, bold=True)
        self.day = 1
        self.coins = 30
        self.selected_crop = 0
        self.selected_tool = TOOL_PLOW
        self.message = "Attach a tool, click a tile, and let the tractor work."
        self.message_until = pygame.time.get_ticks() + 9000
        self.tiles = self._make_tiles()
        asset_directory = os.path.dirname(background_path)
        self.crop_sprites = self._load_crop_sprites(asset_directory)
        self.ground_sprites = self._build_ground_textures()
        self.machine_sprites = self._build_machine_assets()
        self.tractor_position = (200, 600)
        self.active_job: dict[str, object] | None = None

        self.crop_buttons = [
            pygame.Rect(22 + index * 154, 64, 144, 40)
            for index in range(len(CROPS))
        ]
        self.tool_buttons = [
            pygame.Rect(22 + index * 154, 108, 144, 36)
            for index in range(len(TOOLS))
        ]
        self.next_day_button = pygame.Rect(1068, 18, 188, 46)

    @staticmethod
    def _make_tiles() -> list[PlotTile]:
        tiles: list[PlotTile] = []
        plots = (
            (pygame.Rect(450, 129, 790, 207), 10, 3),
            (pygame.Rect(535, 464, 666, 218), 8, 2),
        )
        gap = 5
        for area, columns, rows in plots:
            cell_size = min(
                (area.width - gap * (columns + 1)) // columns,
                (area.height - gap * (rows + 1)) // rows,
            )
            grid_width = columns * cell_size + gap * (columns + 1)
            grid_height = rows * cell_size + gap * (rows + 1)
            x_offset = (area.width - grid_width) // 2
            y_offset = (area.height - grid_height) // 2
            for row in range(rows):
                for column in range(columns):
                    x = area.x + x_offset + gap + column * (cell_size + gap)
                    y = area.y + y_offset + gap + row * (cell_size + gap)
                    tiles.append(PlotTile(pygame.Rect(x, y, cell_size, cell_size)))
        return tiles

    def _load_crop_sprites(
        self, asset_directory: str
    ) -> dict[tuple[str, int, tuple[int, int]], pygame.Surface]:
        tile_sizes = {tile.rect.size for tile in self.tiles}
        sprites: dict[tuple[str, int, tuple[int, int]], pygame.Surface] = {}
        freshly_planted = pygame.image.load(
            os.path.join(asset_directory, "crop_planted.png")
        ).convert_alpha()
        for crop in CROPS:
            for size in tile_sizes:
                sprites[(crop.name, 0, size)] = pygame.transform.smoothscale(
                    freshly_planted, size
                )
            for stage in range(1, 6):
                image_path = os.path.join(
                    asset_directory, f"{crop.sprite_prefix}_stage_{stage}.png"
                )
                image = pygame.image.load(str(image_path)).convert_alpha()
                for size in tile_sizes:
                    sprites[(crop.name, stage, size)] = pygame.transform.smoothscale(
                        image, size
                    )
        return sprites

    def _build_ground_textures(
        self,
    ) -> dict[tuple[str, tuple[int, int]], pygame.Surface]:
        textures: dict[tuple[str, tuple[int, int]], pygame.Surface] = {}
        tile_sizes = {tile.rect.size for tile in self.tiles}
        for size in tile_sizes:
            tilled = pygame.Surface(size, pygame.SRCALPHA)
            tilled.fill((0, 0, 0, 0))
            pygame.draw.rect(
                tilled,
                (104, 66, 39, 200),
                tilled.get_rect(),
                border_radius=6,
            )
            for y in range(4, size[1], 6):
                pygame.draw.line(
                    tilled,
                    (74, 46, 28, 180),
                    (3, y),
                    (size[0] - 3, y),
                    1,
                )
            textures[("tilled", size)] = tilled

            planted = tilled.copy()
            for x in range(4, size[0], 8):
                pygame.draw.circle(
                    planted,
                    (160, 122, 72, 210),
                    (x, size[1] // 2),
                    1,
                )
            textures[("planted", size)] = planted
        return textures

    @staticmethod
    def _build_machine_assets() -> dict[str, pygame.Surface]:
        assets: dict[str, pygame.Surface] = {}

        tractor = pygame.Surface((116, 72), pygame.SRCALPHA)
        pygame.draw.rect(tractor, (32, 132, 75), (20, 20, 70, 32), border_radius=8)
        pygame.draw.rect(tractor, (67, 166, 101), (47, 8, 38, 22), border_radius=4)
        pygame.draw.rect(tractor, (130, 195, 220), (54, 11, 24, 14), border_radius=3)
        pygame.draw.circle(tractor, (32, 32, 32), (30, 58), 14)
        pygame.draw.circle(tractor, (32, 32, 32), (86, 56), 11)
        pygame.draw.circle(tractor, (110, 110, 110), (30, 58), 5)
        pygame.draw.circle(tractor, (110, 110, 110), (86, 56), 4)
        assets["tractor"] = tractor

        plow = pygame.Surface((74, 44), pygame.SRCALPHA)
        pygame.draw.rect(plow, (120, 120, 130), (6, 15, 58, 7), border_radius=3)
        pygame.draw.polygon(plow, (82, 82, 92), [(15, 22), (25, 38), (8, 38)])
        pygame.draw.polygon(plow, (82, 82, 92), [(35, 22), (45, 38), (28, 38)])
        pygame.draw.polygon(plow, (82, 82, 92), [(55, 22), (65, 38), (48, 38)])
        assets[TOOL_PLOW] = plow

        planter = pygame.Surface((74, 44), pygame.SRCALPHA)
        pygame.draw.rect(planter, (173, 82, 26), (8, 12, 56, 20), border_radius=6)
        pygame.draw.circle(planter, (35, 35, 35), (18, 35), 6)
        pygame.draw.circle(planter, (35, 35, 35), (54, 35), 6)
        pygame.draw.rect(planter, (226, 170, 47), (12, 17, 48, 5), border_radius=2)
        assets[TOOL_PLANTER] = planter

        spreader = pygame.Surface((74, 44), pygame.SRCALPHA)
        pygame.draw.rect(spreader, (84, 146, 202), (14, 11, 46, 22), border_radius=6)
        pygame.draw.rect(spreader, (180, 193, 214), (21, 17, 32, 8), border_radius=2)
        pygame.draw.polygon(spreader, (215, 225, 238), [(37, 30), (57, 40), (17, 40)])
        assets[TOOL_SPREADER] = spreader

        return assets

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.QUIT:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_q):
                return False
            if event.key == pygame.K_SPACE:
                self.next_day()
            elif pygame.K_1 <= event.key <= pygame.K_3:
                self.selected_crop = event.key - pygame.K_1
                self.set_message(
                    f"{CROPS[self.selected_crop].name} seeds selected for planter jobs."
                )
            elif event.key == pygame.K_z:
                self.selected_tool = TOOL_PLOW
                self.set_message("Plow attached to tractor.")
            elif event.key == pygame.K_x:
                self.selected_tool = TOOL_PLANTER
                self.set_message("Planter attached to tractor.")
            elif event.key == pygame.K_c:
                self.selected_tool = TOOL_SPREADER
                self.set_message("Fertilizer spreader attached to tractor.")
            return True

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            position = event.pos
            for index, button in enumerate(self.crop_buttons):
                if button.collidepoint(position):
                    self.selected_crop = index
                    self.set_message(f"{CROPS[index].name} seeds selected.")
                    return True
            for index, button in enumerate(self.tool_buttons):
                if button.collidepoint(position):
                    self.selected_tool = TOOLS[index]
                    self.set_message(f"{TOOLS[index]} attached.")
                    return True
            if self.next_day_button.collidepoint(position):
                self.next_day()
                return True
            for tile in self.tiles:
                if tile.rect.collidepoint(position):
                    self.use_tile(tile)
                    return True
        return True

    def set_message(self, message: str) -> None:
        self.message = message
        self.message_until = pygame.time.get_ticks() + 4500

    def use_tile(self, tile: PlotTile) -> None:
        if self.active_job is not None:
            self.set_message("Tractor is busy. Wait for the current field job to finish.")
            return

        if tile.crop is not None and tile.growth >= 5:
            crop = tile.crop
            self.coins += crop.sell_price
            if crop.regrows_after_harvest:
                tile.growth = 1
                tile.soil_phase = "planted"
                self.set_message(f"Harvested {crop.name} for ${crop.sell_price}. It regrows.")
            else:
                tile.crop = None
                tile.growth = 0
                tile.soil_phase = "tilled"
                tile.fertilized = False
                self.set_message(f"Harvested {crop.name} for ${crop.sell_price}.")
            return

        if self.selected_tool == TOOL_PLOW:
            if tile.crop is not None:
                self.set_message("This tile has a crop. Harvest first, then till.")
                return
            plow_targets = [candidate for candidate in self.tiles if candidate.crop is None]
            if not plow_targets:
                self.set_message("No empty tiles available to till.")
                return
            self.start_job(tile, plow_targets, TOOL_PLOW, PLOW_DURATION_MS)
            return

        if self.selected_tool == TOOL_PLANTER:
            crop = CROPS[self.selected_crop]
            if tile.soil_phase != "tilled" or tile.crop is not None:
                self.set_message("Planter needs empty tilled soil.")
                return
            plant_targets = [
                candidate
                for candidate in self.tiles
                if candidate.soil_phase == "tilled" and candidate.crop is None
            ]
            if not plant_targets:
                self.set_message("No tilled empty tiles available for planting.")
                return
            total_cost = crop.seed_cost * len(plant_targets)
            if self.coins < total_cost:
                self.set_message(
                    f"Not enough coins for full-field {crop.name} planting (${total_cost} needed)."
                )
                return
            self.coins -= total_cost
            self.start_job(tile, plant_targets, TOOL_PLANTER, PLANT_DURATION_MS, crop)
            return

        if self.selected_tool == TOOL_SPREADER:
            if tile.crop is None:
                self.set_message("Spread fertilizer on planted crops only.")
                return
            if tile.fertilized:
                self.set_message("This tile is already fertilized.")
                return
            spread_targets = [
                candidate
                for candidate in self.tiles
                if candidate.crop is not None and not candidate.fertilized
            ]
            if not spread_targets:
                self.set_message("No planted tiles need fertilizer right now.")
                return
            self.start_job(tile, spread_targets, TOOL_SPREADER, FERTILIZE_DURATION_MS)

    def start_job(
        self,
        tile: PlotTile,
        targets: list[PlotTile],
        tool: str,
        duration_ms: int,
        crop: Crop | None = None,
    ) -> None:
        self.tractor_position = tile.rect.center
        self.active_job = {
            "tile": tile,
            "tool": tool,
            "duration_ms": duration_ms,
            "start_ms": pygame.time.get_ticks(),
            "crop": crop,
            "targets": targets,
        }
        self.set_message(
            f"{tool} started for {len(targets)} tiles ({self._format_seconds(duration_ms // 1000)})."
        )

    def update(self) -> None:
        if self.active_job is None:
            return

        now = pygame.time.get_ticks()
        started = int(self.active_job["start_ms"])
        duration = int(self.active_job["duration_ms"])
        if now - started < duration:
            return

        tile = self.active_job["tile"]
        tool = self.active_job["tool"]
        crop = self.active_job["crop"]
        targets = self.active_job.get("targets", [])
        if (
            not isinstance(tile, PlotTile)
            or not isinstance(tool, str)
            or not isinstance(targets, list)
        ):
            self.active_job = None
            return
        valid_targets = [candidate for candidate in targets if isinstance(candidate, PlotTile)]

        if tool == TOOL_PLOW:
            for candidate in valid_targets:
                candidate.soil_phase = "tilled"
                candidate.crop = None
                candidate.growth = 0
                candidate.fertilized = False
            self.set_message(f"Tilling complete across {len(valid_targets)} tiles.")
        elif tool == TOOL_PLANTER and isinstance(crop, Crop):
            for candidate in valid_targets:
                candidate.soil_phase = "planted"
                candidate.crop = crop
                candidate.growth = 0
                candidate.fertilized = False
            self.set_message(
                f"Planting complete: {crop.name} seeded on {len(valid_targets)} tiles."
            )
        elif tool == TOOL_SPREADER:
            for candidate in valid_targets:
                candidate.fertilized = True
            self.set_message(f"Fertilizer spread complete on {len(valid_targets)} tiles.")

        self.active_job = None

    def next_day(self) -> None:
        grew = 0
        boosted = 0
        ready = 0
        for tile in self.tiles:
            if tile.crop is None:
                continue

            growth_step = 2 if tile.fertilized else 1
            if tile.fertilized:
                boosted += 1
            previous = tile.growth
            tile.growth = min(tile.growth + growth_step, 5)
            if tile.growth > previous:
                grew += 1
            if tile.growth >= 5:
                ready += 1
            tile.fertilized = False

        self.day += 1
        self.set_message(
            f"Day {self.day}: {grew} crops grew, {boosted} got fertilizer boost, {ready} are harvest-ready."
        )

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.background, (0, 0))
        self.draw_tiles(surface)
        self.draw_tractor(surface)
        self.draw_hud(surface)

    def draw_tiles(self, surface: pygame.Surface) -> None:
        # Tiles are interaction zones only; textures appear after field work completes.
        for tile in self.tiles:
            if tile.soil_phase == "tilled":
                surface.blit(self.ground_sprites[("tilled", tile.rect.size)], tile.rect)
            elif tile.soil_phase == "planted":
                surface.blit(self.ground_sprites[("planted", tile.rect.size)], tile.rect)

            if tile.crop is not None:
                self.draw_crop(surface, tile)

            if tile.fertilized:
                pygame.draw.circle(
                    surface, (129, 212, 98), (tile.rect.right - 10, tile.rect.top + 10), 4
                )

    def draw_crop(self, surface: pygame.Surface, tile: PlotTile) -> None:
        crop = tile.crop
        if crop is None:
            return

        time_now = pygame.time.get_ticks()
        phase = (tile.rect.x + tile.rect.y) * 0.02
        sway_y = int(math.sin(time_now / 230 + phase) * 2)
        crop_rect = tile.rect.move(0, sway_y)

        surface.blit(
            self.crop_sprites[(crop.name, tile.growth, tile.rect.size)],
            crop_rect,
        )

        if tile.growth >= 5:
            glow = 3 + int((math.sin(time_now / 180 + phase) + 1) * 1.5)
            pygame.draw.circle(
                surface,
                (255, 226, 115),
                (tile.rect.right - 11, tile.rect.top + 10),
                glow,
            )

    def draw_tractor(self, surface: pygame.Surface) -> None:
        tractor = self.machine_sprites["tractor"]
        time_now = pygame.time.get_ticks()
        bob_offset = 0
        if self.active_job is not None:
            bob_offset = int(math.sin(time_now / 140) * 2)

        tractor_rect = tractor.get_rect(
            center=(self.tractor_position[0], self.tractor_position[1] + bob_offset)
        )
        surface.blit(tractor, tractor_rect)

        if self.active_job is not None:
            puff_size = 3 + int((math.sin(time_now / 220) + 1) * 2)
            puff_color = (210, 220, 220)
            pygame.draw.circle(
                surface,
                puff_color,
                (tractor_rect.left + 18, tractor_rect.top + 10),
                puff_size,
            )

        tool_name = self.selected_tool
        if self.active_job is not None:
            active_tool = self.active_job.get("tool")
            if isinstance(active_tool, str):
                tool_name = active_tool

        tool = self.machine_sprites[tool_name]
        tool_bounce = int(math.sin(time_now / 120 + 0.8) * 1)
        tool_rect = tool.get_rect(
            midleft=(tractor_rect.right - 6, tractor_rect.centery + 4 + tool_bounce)
        )
        surface.blit(tool, tool_rect)

    def draw_hud(self, surface: pygame.Surface) -> None:
        header = pygame.Surface((WIDTH, 152), pygame.SRCALPHA)
        header.fill((29, 49, 34, 225))
        surface.blit(header, (0, 0))

        self.draw_text(surface, "LITTLE ACRES", self.title_font, (248, 232, 183), (22, 8))
        self.draw_text(surface, f"DAY {self.day}", self.font, (255, 255, 255), (250, 17))
        self.draw_text(
            surface,
            f"${self.coins}",
            self.font,
            (255, 221, 110),
            (365, 17),
        )
        self.draw_text(
            surface,
            "Choose seeds:",
            self.small_font,
            (222, 231, 208),
            (22, 47),
        )

        for index, (button, crop) in enumerate(zip(self.crop_buttons, CROPS)):
            color = (104, 133, 71) if index == self.selected_crop else (58, 83, 60)
            pygame.draw.rect(surface, color, button, border_radius=8)
            pygame.draw.rect(
                surface,
                (226, 211, 159),
                button,
                2 if index == self.selected_crop else 1,
                border_radius=8,
            )
            label = f"{index + 1}  {crop.name}  ${crop.seed_cost}"
            self.draw_text(
                surface,
                label,
                self.small_font,
                (255, 255, 255),
                (button.x + 9, button.y + 11),
            )

        for index, button in enumerate(self.tool_buttons):
            tool = TOOLS[index]
            color = (123, 108, 58) if self.selected_tool == tool else (70, 66, 52)
            pygame.draw.rect(surface, color, button, border_radius=8)
            pygame.draw.rect(
                surface,
                (226, 211, 159),
                button,
                2 if self.selected_tool == tool else 1,
                border_radius=8,
            )
            self.draw_text(
                surface,
                f"{tool}",
                self.small_font,
                (255, 255, 255),
                (button.x + 36, button.y + 10),
            )

        pygame.draw.rect(
            surface,
            (154, 105, 47),
            self.next_day_button,
            border_radius=9,
        )
        pygame.draw.rect(
            surface,
            (247, 215, 146),
            self.next_day_button,
            2,
            border_radius=9,
        )
        self.draw_text(
            surface,
            "NEXT DAY  [SPACE]",
            self.small_font,
            (255, 255, 255),
            (self.next_day_button.x + 13, self.next_day_button.y + 15),
        )

        instructions = "Tools: [Z] Plow  [X] Planter  [C] Spreader  |  Click mature crops to harvest"
        self.draw_text(
            surface,
            instructions,
            self.small_font,
            (241, 238, 216),
            (510, 57),
        )

        if self.active_job is not None:
            remaining_text = self._active_job_countdown_text()
            if remaining_text:
                self.draw_text(
                    surface,
                    remaining_text,
                    self.small_font,
                    (173, 230, 160),
                    (510, 82),
                )
        elif self.message and pygame.time.get_ticks() < self.message_until:
            self.draw_text(
                surface,
                self.message,
                self.small_font,
                (255, 232, 166),
                (510, 82),
            )

    def _active_job_countdown_text(self) -> str:
        if self.active_job is None:
            return ""
        started = int(self.active_job["start_ms"])
        duration = int(self.active_job["duration_ms"])
        tool = self.active_job["tool"]
        if not isinstance(tool, str):
            return ""
        elapsed = pygame.time.get_ticks() - started
        remaining = max(0, (duration - elapsed + 999) // 1000)
        return f"{tool} in progress: {self._format_seconds(remaining)} remaining"

    @staticmethod
    def _format_seconds(total_seconds: int) -> str:
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes}:{seconds:02d}"

    @staticmethod
    def draw_text(
        surface: pygame.Surface,
        text: str,
        font: pygame.font.Font,
        color: tuple[int, int, int],
        position: tuple[int, int],
    ) -> None:
        surface.blit(font.render(text, True, color), position)


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Farming Simulator")
    background_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), BACKGROUND_FILE
    )
    if not os.path.isfile(background_path):
        raise FileNotFoundError(
            f"Farm background image not found: {background_path}"
        )

    game = FarmGame(background_path)
    canvas = pygame.Surface((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    running = True
    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.MOUSEBUTTONDOWN:
                    scaled_event = pygame.event.Event(
                        event.type,
                        {
                            "pos": (
                                event.pos[0] * WIDTH // screen.get_width(),
                                event.pos[1] * HEIGHT // screen.get_height(),
                            ),
                            "button": event.button,
                        },
                    )
                    running = game.handle_event(scaled_event)
                else:
                    running = game.handle_event(event)
            game.update()
            game.draw(canvas)
            pygame.transform.smoothscale(canvas, screen.get_size(), screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        pygame.quit()


if __name__ == "__main__":
    os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
    main()
