"""A small, mouse-driven farming game built around the included farm scene."""

import os

import pygame


WIDTH = 1280
HEIGHT = 720
BACKGROUND_FILE = "farm background.png"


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
        watered: bool = False,
    ) -> None:
        self.rect = rect
        self.crop = crop
        self.growth = growth
        self.watered = watered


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
        self.message = "Plant a seed, water it, then press SPACE to start a new day."
        self.message_until = pygame.time.get_ticks() + 9000
        self.tiles = self._make_tiles()
        asset_directory = os.path.dirname(background_path)
        self.crop_sprites = self._load_crop_sprites(asset_directory)
        self.crop_buttons = [
            pygame.Rect(22 + index * 154, 64, 144, 40)
            for index in range(len(CROPS))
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
                    f"{CROPS[self.selected_crop].name} seeds selected."
                )
            return True

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            position = event.pos
            for index, button in enumerate(self.crop_buttons):
                if button.collidepoint(position):
                    self.selected_crop = index
                    self.set_message(f"{CROPS[index].name} seeds selected.")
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
        if tile.crop is None:
            crop = CROPS[self.selected_crop]
            if self.coins < crop.seed_cost:
                self.set_message(
                    f"Not enough coins for {crop.name} seeds "
                    f"(${crop.seed_cost} needed)."
                )
                return
            self.coins -= crop.seed_cost
            tile.crop = crop
            tile.growth = 0
            tile.watered = False
            self.set_message(
                f"{crop.name} planted. Click it again to water it."
            )
        elif tile.growth >= 5:
            crop = tile.crop
            self.coins += crop.sell_price
            if crop.regrows_after_harvest:
                tile.growth = 1
                self.set_message(
                    f"Harvested grass for ${crop.sell_price}! "
                    "It will regrow from stage 1."
                )
            else:
                tile.crop = None
                tile.growth = 0
                self.set_message(
                    f"Harvested {crop.name} for ${crop.sell_price}. "
                    "Plant new seeds for next year."
                )
            tile.watered = False
        elif tile.watered:
            self.set_message("Already watered today. Come back tomorrow!")
        else:
            tile.watered = True
            self.set_message(f"{tile.crop.name} watered. Nice work!")

    def next_day(self) -> None:
        ready = 0
        thirsty = 0
        for tile in self.tiles:
            if tile.crop is None:
                continue
            if tile.watered:
                tile.growth = min(tile.growth + 1, 5)
                ready += 1
            else:
                thirsty += 1
            tile.watered = False
        self.day += 1
        if thirsty and ready:
            self.set_message(
                f"Day {self.day}: {ready} crops grew; "
                f"{thirsty} need water."
            )
        elif thirsty:
            self.set_message(
                f"Day {self.day}: crops need water before they can grow."
            )
        elif ready:
            self.set_message(f"Day {self.day}: {ready} crops grew!")
        else:
            self.set_message(f"Day {self.day}: time to plant something!")

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.background, (0, 0))
        self.draw_tiles(surface)
        self.draw_hud(surface)

    def draw_tiles(self, surface: pygame.Surface) -> None:
        grid_layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for tile in self.tiles:
            pygame.draw.rect(
                grid_layer, (75, 43, 26, 42), tile.rect, border_radius=8
            )
            pygame.draw.rect(
                grid_layer, (247, 213, 152, 72), tile.rect, 1, border_radius=8
            )
        surface.blit(grid_layer, (0, 0))

        # Draw crops after the translucent plot guides so the plants stay crisp.
        for tile in self.tiles:
            if tile.crop is not None:
                self.draw_crop(surface, tile)

    def draw_crop(self, surface: pygame.Surface, tile: PlotTile) -> None:
        crop = tile.crop
        if crop is None:
            return

        rect = tile.rect
        surface.blit(
            self.crop_sprites[(crop.name, tile.growth, rect.size)],
            rect,
        )

        if tile.watered:
            pygame.draw.circle(
                surface, (104, 190, 218), (rect.right - 10, rect.top + 10), 4
            )
        if tile.growth >= 5:
            pygame.draw.circle(
                surface, (255, 226, 115), (rect.right - 11, rect.top + 10), 4
            )

    def draw_hud(self, surface: pygame.Surface) -> None:
        header = pygame.Surface((WIDTH, 124), pygame.SRCALPHA)
        header.fill((29, 49, 34, 225))
        surface.blit(header, (0, 0))

        self.draw_text(surface, "LITTLE ACRES", self.title_font, (248, 232, 183), (22, 8))
        self.draw_text(surface, f"DAY {self.day}", self.font, (255, 255, 255), (250, 17))
        self.draw_text(
            surface, f"${self.coins}", self.font, (255, 221, 110), (365, 17)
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

        pygame.draw.rect(
            surface, (154, 105, 47), self.next_day_button, border_radius=9
        )
        pygame.draw.rect(
            surface, (247, 215, 146), self.next_day_button, 2, border_radius=9
        )
        self.draw_text(
            surface,
            "NEXT DAY  [SPACE]",
            self.small_font,
            (255, 255, 255),
            (self.next_day_button.x + 13, self.next_day_button.y + 15),
        )

        instructions = "Click soil to plant  |  Click crops to water or harvest"
        self.draw_text(
            surface,
            instructions,
            self.small_font,
            (241, 238, 216),
            (510, 57),
        )
        if self.message and pygame.time.get_ticks() < self.message_until:
            self.draw_text(
                surface,
                self.message,
                self.small_font,
                (255, 232, 166),
                (510, 82),
            )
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
            game.draw(canvas)
            pygame.transform.smoothscale(canvas, screen.get_size(), screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        pygame.quit()


if __name__ == "__main__":
    os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
    main()